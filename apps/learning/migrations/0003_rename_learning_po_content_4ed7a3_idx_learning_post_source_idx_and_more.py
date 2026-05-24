from django.db import migrations


OLD_SOURCE_INDEX = "learning_po_content_4ed7a3_idx"
OLD_STATUS_INDEX = "learning_po_content_9a2a42_idx"

NEW_SOURCE_INDEX = "learning_post_source_idx"
NEW_STATUS_INDEX = "learning_post_status_idx"

TABLE_NAME = "content_contentlearningpost"


def rename_or_recreate_indexes(apps, schema_editor):
    vendor = schema_editor.connection.vendor

    with schema_editor.connection.cursor() as cursor:
        if vendor == "postgresql":
            cursor.execute(
                f'ALTER INDEX IF EXISTS "{OLD_SOURCE_INDEX}" RENAME TO "{NEW_SOURCE_INDEX}";'
            )
            cursor.execute(
                f'ALTER INDEX IF EXISTS "{OLD_STATUS_INDEX}" RENAME TO "{NEW_STATUS_INDEX}";'
            )
            return

        # SQLite ve diğer basit local DB'ler için:
        # SQLite doğrudan ALTER INDEX RENAME desteklemez.
        cursor.execute(f'DROP INDEX IF EXISTS "{OLD_SOURCE_INDEX}";')
        cursor.execute(f'DROP INDEX IF EXISTS "{OLD_STATUS_INDEX}";')

        cursor.execute(
            f'''
            CREATE INDEX IF NOT EXISTS "{NEW_SOURCE_INDEX}"
            ON "{TABLE_NAME}" ("content_id", "language_code", "source_key");
            '''
        )
        cursor.execute(
            f'''
            CREATE INDEX IF NOT EXISTS "{NEW_STATUS_INDEX}"
            ON "{TABLE_NAME}" ("content_id", "status");
            '''
        )


def reverse_rename_or_recreate_indexes(apps, schema_editor):
    vendor = schema_editor.connection.vendor

    with schema_editor.connection.cursor() as cursor:
        if vendor == "postgresql":
            cursor.execute(
                f'ALTER INDEX IF EXISTS "{NEW_SOURCE_INDEX}" RENAME TO "{OLD_SOURCE_INDEX}";'
            )
            cursor.execute(
                f'ALTER INDEX IF EXISTS "{NEW_STATUS_INDEX}" RENAME TO "{OLD_STATUS_INDEX}";'
            )
            return

        cursor.execute(f'DROP INDEX IF EXISTS "{NEW_SOURCE_INDEX}";')
        cursor.execute(f'DROP INDEX IF EXISTS "{NEW_STATUS_INDEX}";')

        cursor.execute(
            f'''
            CREATE INDEX IF NOT EXISTS "{OLD_SOURCE_INDEX}"
            ON "{TABLE_NAME}" ("content_id", "language_code", "source_key");
            '''
        )
        cursor.execute(
            f'''
            CREATE INDEX IF NOT EXISTS "{OLD_STATUS_INDEX}"
            ON "{TABLE_NAME}" ("content_id", "status");
            '''
        )


class Migration(migrations.Migration):

    dependencies = [
        ("learning", "0002_backfill_learning_data"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunPython(
                    rename_or_recreate_indexes,
                    reverse_rename_or_recreate_indexes,
                ),
            ],
            state_operations=[
                migrations.RenameIndex(
                    model_name="contentlearningpost",
                    old_name=OLD_SOURCE_INDEX,
                    new_name=NEW_SOURCE_INDEX,
                ),
                migrations.RenameIndex(
                    model_name="contentlearningpost",
                    old_name=OLD_STATUS_INDEX,
                    new_name=NEW_STATUS_INDEX,
                ),
            ],
        ),
    ]