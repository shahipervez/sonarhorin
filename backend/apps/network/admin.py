from django.contrib import admin

from .models import Connection, Message, Post, PostComment


@admin.register(Connection)
class ConnectionAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("from_user__email", "to_user__email")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("sender", "recipient", "room", "text", "created_at", "hidden")
    list_filter = ("room", "hidden")
    list_editable = ("hidden",)
    search_fields = ("text", "sender__email")


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ["id", "author", "kind", "text", "created_at", "hidden"]
    list_filter = ["kind", "hidden"]
    list_editable = ["hidden"]
    search_fields = ["text", "author__email"]


@admin.register(PostComment)
class PostCommentAdmin(admin.ModelAdmin):
    list_display = ["id", "post", "author", "text", "hidden"]
    list_editable = ["hidden"]
