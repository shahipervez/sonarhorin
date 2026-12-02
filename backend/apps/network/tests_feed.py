from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Connection

U = get_user_model()


class FeedTests(TestCase):
    def setUp(self):
        self.a = U.objects.create_user(email="a@x.com", password="Str0ng!pass-word", full_name="Ana Rahman")
        self.b = U.objects.create_user(email="b@x.com", password="Str0ng!pass-word", full_name="Bilal Khan")
        self.c = U.objects.create_user(email="c@x.com", password="Str0ng!pass-word", full_name="Chaya Das")
        Connection.objects.create(from_user=self.a, to_user=self.b, status="accepted")
        self.ca, self.cb, self.cc = APIClient(), APIClient(), APIClient()
        self.ca.force_authenticate(self.a); self.cb.force_authenticate(self.b); self.cc.force_authenticate(self.c)

    def test_post_like_comment_delete(self):
        self.assertEqual(APIClient().get("/api/network/posts/").status_code, 401)
        p = self.ca.post("/api/network/posts/", {"text": "Got my first job at a bank! 🎉", "kind": "win"}, format="json").json()
        self.cc.post("/api/network/posts/", {"text": "Anyone hiring QA freshers?", "kind": "question"}, format="json")
        feed = self.cb.get("/api/network/posts/").json()["posts"]
        self.assertEqual(len(feed), 2)
        self.assertEqual(len(self.cb.get("/api/network/posts/?kind=question").json()["posts"]), 1)
        net = self.cb.get("/api/network/posts/?scope=network").json()["posts"]
        self.assertEqual([x["author"]["full_name"] for x in net], ["Ana Rahman"])
        self.assertTrue(self.cb.post(f"/api/network/posts/{p['id']}/like/").json()["liked"])
        self.assertFalse(self.cb.post(f"/api/network/posts/{p['id']}/like/").json()["liked"])
        self.cb.post(f"/api/network/posts/{p['id']}/like/")
        self.cb.post(f"/api/network/posts/{p['id']}/comments/", {"text": "Congrats!"}, format="json")
        got = [x for x in self.ca.get("/api/network/posts/").json()["posts"] if x["id"] == p["id"]][0]
        self.assertEqual((got["likes"], got["comments"], got["kind"]), (1, 1, "win"))
        self.assertEqual(self.cb.delete(f"/api/network/posts/{p['id']}/").status_code, 404)  # not the author
        self.assertEqual(self.ca.delete(f"/api/network/posts/{p['id']}/").status_code, 204)

    def test_rejects_empty_and_bad_link(self):
        self.assertEqual(self.ca.post("/api/network/posts/", {"text": " "}, format="json").status_code, 400)
        p = self.ca.post("/api/network/posts/", {"text": "Read this", "link": "javascript:alert(1)"}, format="json").json()
        self.assertEqual(p["link"], "")
