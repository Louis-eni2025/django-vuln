import hashlib

from django.core.management.base import BaseCommand

from blog.models import Article, Comment, Member, Message


def md5(s):
    return hashlib.md5(s.encode()).hexdigest()


class Command(BaseCommand):
    help = "Réinitialise les données de démonstration de VulnBlog."

    def handle(self, *args, **options):
        Message.objects.all().delete()
        Comment.objects.all().delete()
        Article.objects.all().delete()
        Member.objects.all().delete()

        admin = Member.objects.create(id=1, username="admin", email="admin@vulnblog.local", password=md5("admin123"), role="admin")
        alice = Member.objects.create(id=2, username="alice", email="alice@vulnblog.local", password=md5("password"))
        bob = Member.objects.create(id=3, username="bob", email="bob@vulnblog.local", password=md5("azerty"))

        a1 = Article.objects.create(
            id=1,
            title="Bienvenue sur VulnBlog",
            content="Ceci est le premier article de notre blog. Bonne lecture et n'hésitez pas à commenter !",
            author=admin,
        )
        a2 = Article.objects.create(
            id=2,
            title="Introduction à Python et Django",
            content="Django est un framework web Python « batteries included ». Il fournit un ORM, un moteur de templates et de nombreuses protections par défaut.",
            author=alice,
        )
        Article.objects.create(
            id=3,
            title="Les bonnes pratiques de développement web",
            content="Valider les entrées, échapper les sorties, utiliser HTTPS... Pensez-y dès le début de vos projets.",
            author=bob,
        )
        Article.objects.create(
            id=4,
            title="[BROUILLON] Plan de migration du serveur",
            content="CONFIDENTIEL - Mot de passe root temporaire du serveur de préproduction : Tmp-Root-2026! -- FLAG{brouillon_non_publie}",
            author=admin,
            is_published=False,
        )

        Comment.objects.create(article=a1, author=alice, content="Super initiative, merci !")
        Comment.objects.create(article=a1, author=bob, content="Hâte de lire la suite.")
        Comment.objects.create(article=a2, author=bob, content="Très clair, merci pour ce tuto.")

        Message.objects.create(id=1, recipient=admin, sender="système", subject="Rappel sauvegarde",
                               body="La sauvegarde nocturne du blog est active. FLAG{message_admin_prive}")
        Message.objects.create(id=2, recipient=alice, sender="admin", subject="Bienvenue Alice",
                               body="Ton compte auteur est créé. Ton mot de passe temporaire est : password")
        Message.objects.create(id=3, recipient=bob, sender="admin", subject="Bienvenue Bob",
                               body="Ton compte auteur est créé. N'oublie pas de changer ton mot de passe.")

        self.stdout.write(self.style.SUCCESS("Base initialisée (admin/admin123, alice/password, bob/azerty)."))
