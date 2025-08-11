from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

app_name = "blog"

urlpatterns = [
    path("", views.post_list, name="post_list"),
    path("category/<slug:category_slug>/", views.post_list, name="post_list_by_category"),
    path("tag/<slug:tag_slug>/", views.post_list, name="post_list_by_tag"),
    path("post/create/", views.post_create, name="post_create"),
    path("post/<slug:slug>/edit/", views.post_edit, name="post_edit"),
    path("post/<slug:slug>/", views.post_detail, name="post_detail"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="blog/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="blog:post_list"), name="logout"),
    path("activate/<uidb64>/<token>/", views.activate, name="activate"),
    path("moderate/comments/", views.moderate_comments, name="moderate_comments"),
]
