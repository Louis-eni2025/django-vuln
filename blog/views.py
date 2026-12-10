import base64
import hashlib
import os

from django.conf import settings
from django.db import connection
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.utils.safestring import mark_safe
from django.views.decorators.csrf import csrf_exempt

from .models import Article, Comment, Member, Message


# ---------------------------------------------------------------- Utilitaires
def md5(text):
    return hashlib.md5(text.encode()).hexdigest()


def get_current_user(request):
    """Retourne le membre connecté (session ou cookie « se souvenir de moi »)."""
    uid = request.session.get("user_id")

    if not uid and request.COOKIES.get("remember"):
        try:
            uid = int(base64.b64decode(request.COOKIES["remember"]))
        except Exception:
            uid = None
        if uid:
            m = Member.objects.filter(id=uid).first()
            if m:
                request.session["user_id"] = m.id
                request.session["role"] = m.role

    if not uid:
        return None
    return Member.objects.filter(id=uid).first()


def login_required_view(view):
    def wrapper(request, *args, **kwargs):
        if not get_current_user(request):
            return redirect("login")
        return view(request, *args, **kwargs)

    return wrapper


# ------------------------------------------------------------------- Accueil
def index(request):
    articles = Article.objects.filter(is_published=True).select_related("author").order_by("-created_at", "-id")
    return render(request, "index.html", {"articles": articles})


# ------------------------------------------------------------------- Article
def article(request):
    article_id = request.GET.get("id", "")

    sql = (
        "SELECT id, title, content, author_id, is_published, created_at "
        "FROM blog_article WHERE id = %s AND is_published = 1" % article_id
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql)
            row = cursor.fetchone()
    except Exception as e:
        return HttpResponse("<pre>Erreur SQL : %s\nRequête : %s</pre>" % (e, sql), status=500)

    if not row:
        return render(request, "article_missing.html", status=404)

    author = Member.objects.filter(id=row[3]).first()
    art = {
        "id": row[0],
        "title": row[1],
        "content": row[2],
        "author": author.username if author else "?",
        "created_at": row[5],
    }

    user = get_current_user(request)
    if request.method == "POST" and user:
        Comment.objects.create(article_id=art["id"], author=user, content=request.POST.get("content", ""))
        return redirect("/article/?id=%s" % art["id"])

    comments = Comment.objects.filter(article_id=art["id"]).select_related("author").order_by("created_at")
    return render(request, "article.html", {"article": art, "comments": comments})


@csrf_exempt
def delete_comment(request):
    user = get_current_user(request)
    if not user:
        return redirect("login")
    Comment.objects.filter(id=request.GET.get("id")).delete()
    return redirect("/article/?id=%s" % request.GET.get("article"))


@login_required_view
def new_article(request):
    if request.method == "POST":
        Article.objects.create(
            title=request.POST["title"],
            content=request.POST["content"],
            author=get_current_user(request),
            is_published=True,
        )
        return redirect("index")
    return render(request, "new_article.html")


# ------------------------------------------------------------ Authentification
def login_view(request):
    error = ""
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = md5(request.POST.get("password", ""))

        sql = "SELECT id, username, role FROM blog_member WHERE username = '%s' AND password = '%s'" % (
            username,
            password,
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                row = cursor.fetchone()
        except Exception as e:
            return HttpResponse("<pre>Erreur SQL : %s\nRequête : %s</pre>" % (e, sql), status=500)

        if row:
            request.session["user_id"] = row[0]
            request.session["role"] = row[2]
            response = redirect("index")
            # Cookie utilisé par l'interface d'administration
            response.set_cookie("role", row[2])
            if request.POST.get("remember"):
                response.set_cookie(
                    "remember", base64.b64encode(str(row[0]).encode()).decode(), max_age=86400 * 30
                )
            return response
        error = "Identifiants incorrects."
    return render(request, "login.html", {"error": error})


def register(request):
    error = ""
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        if len(password) < 3:
            error = "Mot de passe trop court."
        elif Member.objects.filter(username=username).exists():
            error = "Ce nom d'utilisateur existe déjà."
        else:
            Member.objects.create(username=username, email=request.POST.get("email", ""), password=md5(password))
            return redirect("login")
    return render(request, "register.html", {"error": error})


def logout_view(request):
    request.session.flush()
    response = redirect("index")
    response.delete_cookie("remember")
    response.delete_cookie("role")
    return response


# ------------------------------------------------------------------ Recherche
def search(request):
    q = request.GET.get("q", "")
    results = []
    if q:
        results = Article.objects.filter(is_published=True, title__icontains=q) | Article.objects.filter(
            is_published=True, content__icontains=q
        )
    return render(request, "search.html", {"q": mark_safe(q), "results": results})


# --------------------------------------------------------------------- Profil
@csrf_exempt
@login_required_view
def profile(request):
    user = get_current_user(request)
    msg = ""

    if request.method == "POST" and "update_profile" in request.POST:
        user.email = request.POST.get("email", user.email)
        if request.POST.get("new_password"):
            user.password = md5(request.POST["new_password"])
        user.save()
        msg = "Profil mis à jour."

    if request.method == "POST" and request.FILES.get("avatar"):
        f = request.FILES["avatar"]
        dest = os.path.join(settings.MEDIA_ROOT, f.name)
        with open(dest, "wb") as out:
            for chunk in f.chunks():
                out.write(chunk)
        user.avatar = f.name
        user.save()
        msg = "Avatar mis à jour."

    return render(request, "profile.html", {"profile_user": user, "msg": msg})


# ------------------------------------------------------------------ Messagerie
@login_required_view
def messages_list(request):
    user = get_current_user(request)
    msgs = Message.objects.filter(recipient=user).order_by("-created_at")
    return render(request, "messages.html", {"messages_list": msgs})


@login_required_view
def message_detail(request):
    m = Message.objects.filter(id=request.GET.get("id")).first()
    if not m:
        return HttpResponse("<h1>Message introuvable</h1>", status=404)
    return render(request, "message.html", {"m": m})


# --------------------------------------------------------------- Pages statiques
def page(request):
    name = request.GET.get("page", "about.html")
    path = os.path.join(settings.BASE_DIR, "pages", name)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            content = f.read()
    except OSError as e:
        content = "Page introuvable : %s" % e
    return render(request, "page.html", {"content": mark_safe(content)})


# ------------------------------------------------------------- Administration
def admin_panel(request):
    # Seuls les administrateurs peuvent accéder à cette page
    if request.COOKIES.get("role") != "admin":
        return HttpResponseForbidden("<h1>Accès refusé</h1><p>Cette page est réservée aux administrateurs.</p>")

    if request.GET.get("delete_user"):
        Member.objects.filter(id=request.GET["delete_user"]).delete()
        return redirect("admin_panel")

    return render(request, "admin.html", {"members": Member.objects.all()})


# ------------------------------------------------------- Diagnostic / robots
def debug_info(request):
    """Page de diagnostic utilisée pendant le développement."""
    rows = [(k, v) for k, v in sorted(os.environ.items())]
    conf = [(k, getattr(settings, k)) for k in dir(settings) if k.isupper()]
    return render(request, "debug_info.html", {"env": rows, "conf": conf})


def robots(request):
    txt = "User-agent: *\nDisallow: /admin-panel/\nDisallow: /media/\nDisallow: /static/backup.sql\n"
    return HttpResponse(txt, content_type="text/plain")
