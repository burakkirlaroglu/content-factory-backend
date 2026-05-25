# apps/media/services/file_output_guard.py

from pathlib import Path

from django.conf import settings


class GeneratedFileMissingError(FileNotFoundError):
    pass


class GeneratedFileEmptyError(ValueError):
    pass


class FileOutputGuard:
    """
    Validates generated media output files.

    Pipeline rule:
    - DB path alone is not enough.
    - The file must physically exist.
    - The file must be a real file.
    - The file must not be empty.
    """

    @classmethod
    def resolve_path(cls, path: str | None) -> Path | None:
        if not path:
            return None

        file_path = Path(path)

        if file_path.is_absolute():
            return file_path

        return Path(settings.BASE_DIR) / file_path

    @classmethod
    def exists(cls, path: str | None) -> bool:
        file_path = cls.resolve_path(path)

        if file_path is None:
            return False

        return file_path.exists() and file_path.is_file()

    @classmethod
    def exists_and_not_empty(cls, path: str | None) -> bool:
        file_path = cls.resolve_path(path)

        if file_path is None:
            return False

        return (
            file_path.exists()
            and file_path.is_file()
            and file_path.stat().st_size > 0
        )

    @classmethod
    def assert_exists_and_not_empty(cls, path: str | None, label: str) -> Path:
        file_path = cls.resolve_path(path)

        if file_path is None:
            raise GeneratedFileMissingError(f"{label} path is empty.")

        if not file_path.exists():
            raise GeneratedFileMissingError(
                f"{label} file does not exist. path={file_path}"
            )

        if not file_path.is_file():
            raise GeneratedFileMissingError(
                f"{label} path is not a file. path={file_path}"
            )

        if file_path.stat().st_size <= 0:
            raise GeneratedFileEmptyError(
                f"{label} file is empty. path={file_path}"
            )

        return file_path