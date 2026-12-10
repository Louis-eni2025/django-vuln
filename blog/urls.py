from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("article/", views.article, name="article"),
    path("article/new/", views.new_article, name="new_article"),
    path("comment/delete/", views.delete_comment, name="delete_comment"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("search/", views.search, name="search"),
    path("profile/", views.profile, name="profile"),
    path("messages/", views.messages_list, name="messages"),
    path("message/", views.message_detail, name="message"),
    path("page/", views.page, name="page"),
    path("admin-panel/", views.admin_panel, name="admin_panel"),
    path("debug-info/", views.debug_info, name="debug_info"),
    path("robots.txt", views.robots, name="robots"),
]
