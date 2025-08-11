from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django_ckeditor_5.fields import CKEditor5Field
from django.urls import reverse
from PIL import Image
import os
from django.conf import settings
from django.template.defaultfilters import truncatechars

def upload_post_image_path(instance, filename):
    return f"posts/{instance.author.id}/{filename}"

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Tag(models.Model):
    name = models.CharField(max_length=64, unique=True)
    slug = models.SlugField(max_length=80, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class Post(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="posts")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    content = CKEditor5Field('Text', config_name='default')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="posts")
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts")
    image = models.ImageField(upload_to=upload_post_image_path, blank=True, null=True)
    thumbnail = models.ImageField(upload_to="posts/thumbnails/", blank=True, null=True)
    published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    views = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        # ensure slug
        if not self.slug:
            base = slugify(self.title)[:200]
            slug = base
            counter = 1
            # ensure uniqueness
            while Post.objects.filter(slug=slug).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
        # generate thumbnail if image exists
        if self.image and (not self.thumbnail or getattr(self.image, "changed", True)):
            self.make_thumbnail()

    def make_thumbnail(self):
        if not self.image:
            return
        img_path = self.image.path
        thumb_filename = os.path.splitext(os.path.basename(img_path))[0] + "_thumb.jpg"
        thumb_path = os.path.join(settings.MEDIA_ROOT, "posts", "thumbnails", thumb_filename)
        os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
        img = Image.open(img_path)
        img.thumbnail((400, 400))
        img.convert("RGB").save(thumb_path, "JPEG", quality=85)
        # save relative path
        self.thumbnail.name = os.path.join("posts", "thumbnails", thumb_filename)
        super().save(update_fields=["thumbnail"])

    def get_absolute_url(self):
        return reverse("blog:post_detail", kwargs={"slug": self.slug})

    def short_description(self):
        return truncatechars(self.content, 200)

    def __str__(self):
        return self.title

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    name = models.CharField(max_length=80)
    email = models.EmailField()
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Comment by {self.name} on {self.post}"
