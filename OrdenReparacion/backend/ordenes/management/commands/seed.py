from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from ordenes.models import Perfil


class Command(BaseCommand):
    help = 'Crea usuarios de demo para recepción y técnico'

    def handle(self, *args, **options):
        for username, password, rol in [
            ('recepcion', 'recepcion123', 'recepcion'),
            ('tecnico', 'tecnico123', 'tecnico'),
        ]:
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password(password)
                user.save()
                Perfil.objects.update_or_create(user=user, defaults={'rol': rol})
                self.stdout.write(self.style.SUCCESS(f"Usuario '{username}' creado con rol '{rol}'"))
            else:
                Perfil.objects.update_or_create(user=user, defaults={'rol': rol})
                self.stdout.write(f"Usuario '{username}' ya existe, rol actualizado")
