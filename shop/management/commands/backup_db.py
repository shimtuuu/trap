"""Резервное копирование базы данных средствами СУБД (SQLite).

Использует встроенный API резервного копирования SQLite (online backup),
создаёт файл резервной копии в формате BAK и печатает подтверждение.
"""
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Создаёт резервную копию базы данных в формате BAK.'

    def add_arguments(self, parser):
        parser.add_argument('--workstation', default='1', help='Номер рабочего места')
        parser.add_argument('--outdir', default=str(Path(settings.BASE_DIR) / 'backups'))

    def handle(self, *args, **options):
        workstation = options['workstation']
        out_dir = Path(options['outdir'])
        out_dir.mkdir(parents=True, exist_ok=True)
        destination = out_dir / f'user {workstation}.bak'

        source = Path(settings.DATABASES['default']['NAME'])

        src_conn = sqlite3.connect(source)
        dst_conn = sqlite3.connect(destination)
        try:
            src_conn.backup(dst_conn)
        finally:
            dst_conn.close()
            src_conn.close()

        size = destination.stat().st_size
        self.stdout.write(self.style.SUCCESS(
            f'Резервная копия создана: {destination} ({size} байт).'
        ))
