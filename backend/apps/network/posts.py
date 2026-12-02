"""Feed: GET/POST /api/network/posts/  ·  POST /posts/<id>/like/  ·  GET/POST /posts/<id>/comments/  ·  DELETE /posts/<id>/"""
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .models import Connection, Post, PostComment, PostLike
from .views import person


class PostThrottle(UserRateThrottle):
    scope = "posts"
    rate = "20/hour"


class CommentThrottle(UserRateThrottle):
    scope = "comments"
    rate = "60/hour"


def _post(p, me):
    return {"id": p.id, "kind": p.kind, "text": p.text, "link": p.link, "created_at": p.created_at,
            "author": person(p.author), "mine": p.author_id == me.id, "likes": getattr(p, "n_likes", 0),
            "comments": getattr(p, "n_comments", 0), "liked": bool(getattr(p, "liked", False))}


def _comment(c, me):
    return {"id": c.id, "text": c.text, "created_at": c.created_at, "author": person(c.author), "mine": c.author_id == me.id}


class Posts(APIView):
    """GET ?scope=all|network&before=<id> → 20 posts, newest first. POST {text, kind, link}."""

    def get_throttles(self):
        return [PostThrottle()] if self.request.method == "POST" else super().get_throttles()

    def get(self, request):
        me = request.user
        qs = (Post.objects.filter(hidden=False).select_related("author")
              .annotate(n_likes=Count("likes", distinct=True), n_comments=Count("comments", distinct=True),
                        liked=Exists(PostLike.objects.filter(post=OuterRef("pk"), user=me))))
        if request.query_params.get("scope") == "network":
            ids = [me.id]
            for c in Connection.objects.filter(status="accepted").filter(from_user=me).values_list("to_user_id", flat=True):
                ids.append(c)
            for c in Connection.objects.filter(status="accepted").filter(to_user=me).values_list("from_user_id", flat=True):
                ids.append(c)
            qs = qs.filter(author_id__in=ids)
        k = request.query_params.get("kind", "")
        if k in dict(Post.KINDS):
            qs = qs.filter(kind=k)
        b = request.query_params.get("before", "")
        if b.isdigit():
            qs = qs.filter(id__lt=int(b))
        a = request.query_params.get("after", "")
        if a.isdigit():
            qs = qs.filter(id__gt=int(a))
        return Response({"posts": [_post(p, me) for p in qs.order_by("-id")[:20]]})

    def post(self, request):
        text = (request.data.get("text") or "").strip()[:3000]
        if len(text) < 2:
            return Response({"detail": "Write something first."}, status=400)
        kind = request.data.get("kind") if request.data.get("kind") in dict(Post.KINDS) else "update"
        link = (request.data.get("link") or "").strip()[:500]
        if link and not link.startswith(("http://", "https://")):
            link = ""
        p = Post.objects.create(author=request.user, text=text, kind=kind, link=link)
        return Response(_post(p, request.user), status=201)


class PostDetail(APIView):
    def delete(self, request, pk):
        p = get_object_or_404(Post, pk=pk, author=request.user)
        p.delete()
        return Response(status=204)


class Like(APIView):
    def post(self, request, pk):
        p = get_object_or_404(Post, pk=pk, hidden=False)
        obj, created = PostLike.objects.get_or_create(post=p, user=request.user)
        if not created:
            obj.delete()
        return Response({"liked": created, "likes": p.likes.count()})


class Comments(APIView):
    def get_throttles(self):
        return [CommentThrottle()] if self.request.method == "POST" else super().get_throttles()

    def get(self, request, pk):
        p = get_object_or_404(Post, pk=pk, hidden=False)
        return Response({"comments": [_comment(c, request.user) for c in p.comments.filter(hidden=False).select_related("author")]})

    def post(self, request, pk):
        p = get_object_or_404(Post, pk=pk, hidden=False)
        text = (request.data.get("text") or "").strip()[:1000]
        if not text:
            return Response({"detail": "Empty comment."}, status=400)
        c = PostComment.objects.create(post=p, author=request.user, text=text)
        return Response(_comment(c, request.user), status=201)
