"""Share one read-only File3dm across independent inspections."""

from contextlib import contextmanager


@contextmanager
def inspection_file(path, reader=None):
    if reader is None:
        import Rhino

        reader = Rhino.FileIO.File3dm.Read
    archive = reader(str(path))
    if not archive:
        raise IOError(path)
    try:
        yield archive
    finally:
        archive.Dispose()
