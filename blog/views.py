from django.shortcuts import render, get_object_or_404, redirect
from .models import Post, Category, Tag, Comment
from .forms import PostForm, CommentForm, RegisterForm
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib.auth import login, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings

def post_list(request, category_slug=None, tag_slug=None):
    qs = Post.objects.filter(published=True)
    category = None
    tag = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        qs = qs.filter(category=category)
    if tag_slug:
        tag = get_object_or_404(Tag, slug=tag_slug)
        qs = qs.filter(tags=tag)

    # search
    q = request.GET.get("q", '')
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q) | Q(tags__name__icontains=q)).distinct()

    paginator = Paginator(qs, 5)
    page = request.GET.get("page")
    posts = paginator.get_page(page)
    return render(request, "blog/post_list.html", {"posts": posts, "category": category, "tag": tag, "q": q})
def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, published=True)
    
    # Increment view count
    post.views += 1
    post.save(update_fields=["views"])
    
    # Get approved comments
    approved_comments = post.comments.filter(is_approved=True)
    
    comment_form = CommentForm()
    if request.method == "POST" and "submit_comment" in request.POST:
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.post = post
            comment.is_approved = False  # requires moderation
            comment.save()
            messages.success(request, "Thanks — your comment is awaiting moderation.")
            return redirect(post.get_absolute_url())
    
    return render(
        request,
        "blog/post_detail.html",
        {
            "post": post,
            "approved_comments": approved_comments,
            "comment_form": comment_form,
        },
    )

@login_required
def post_create(request):
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            p = form.save(commit=False)
            p.author = request.user
            p.save()
            form.save_m2m()
            messages.success(request, "Post saved.")
            return redirect(p.get_absolute_url())
    else:
        form = PostForm()
    return render(request, "blog/post_form.html", {"form": form})

@login_required
def post_edit(request, slug):
    post = get_object_or_404(Post, slug=slug, author=request.user)
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, "Post updated.")
            return redirect(post.get_absolute_url())
    else:
        form = PostForm(instance=post)
    return render(request, "blog/post_form.html", {"form": form})

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # deactivate until email confirmed
            user.save()
            # send activation email
            current_site = get_current_site(request)
            subject = "Activate your account"
            message = render_to_string("blog/activation_email.html", {
                "user": user,
                "domain": current_site.domain,
                "uid": urlsafe_base64_encode(force_bytes(user.pk)),
                "token": default_token_generator.make_token(user),
            })
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
            messages.success(request, "Check your email for an activation link.")
            return redirect("blog:post_list")
    else:
        form = RegisterForm()
    return render(request, "blog/register.html", {"form": form})

def activate(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except Exception:
        user = None
    if user and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        login(request, user)
        messages.success(request, "Account activated — you are now logged in.")
        return redirect("blog:post_list")
    else:
        messages.error(request, "Activation link invalid!")
        return redirect("blog:post_list")

# Simple admin view for comment moderation
from django.contrib.admin.views.decorators import staff_member_required

@staff_member_required
def moderate_comments(request):
    pending = Comment.objects.filter(is_approved=False)
    if request.method == "POST":
        if "approve" in request.POST:
            c = Comment.objects.get(id=request.POST.get("comment_id"))
            c.is_approved = True
            c.save()
        if "delete" in request.POST:
            Comment.objects.filter(id=request.POST.get("comment_id")).delete()
        return redirect("blog:moderate_comments")
    return render(request, "blog/comment_moderation.html", {"pending": pending})
