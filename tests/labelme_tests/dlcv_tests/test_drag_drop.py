from labelme.dlcv.utils.drag_drop import get_drop_target


def test_get_drop_target_rejects_multiple_targets(tmp_path):
    image_path = tmp_path / "selected.PNG"
    image_path.touch()
    assert get_drop_target([tmp_path, image_path], ["png", "jpg"]) == (None, None)


def test_get_drop_target_image(tmp_path):
    image_path = tmp_path / "selected.PNG"
    image_path.touch()

    directory, filename = get_drop_target([image_path], ["png", ".jpg"])

    assert directory == str(tmp_path)
    assert filename == str(image_path)


class _LocalUrl:
    def __init__(self, path):
        self._path = path

    def toLocalFile(self):
        return self._path


class _MimeData:
    def __init__(self, paths):
        self._urls = [_LocalUrl(path) for path in paths]

    def urls(self):
        return self._urls


class _DropEvent:
    def __init__(self, paths):
        self._mime_data = _MimeData(paths)
        self.accepted = False
        self.ignored = False

    def mimeData(self):
        return self._mime_data

    def accept(self):
        self.accepted = True

    def ignore(self):
        self.ignored = True


def _drop(paths, may_continue=True):
    from labelme.dlcv.app import MainWindow

    opened = []

    class Window:
        @staticmethod
        def mayContinue():
            return may_continue

        @staticmethod
        def _openDirectory(directory, filename=None):
            opened.append((directory, filename))

    event = _DropEvent(paths)
    MainWindow.dropEvent(Window(), event)
    return opened, event


def test_drop_directory_opens_directory(tmp_path):
    opened, event = _drop([str(tmp_path)])

    assert opened == [(str(tmp_path), None)]
    assert event.accepted is True
    assert event.ignored is False


def test_drop_image_opens_parent_directory_and_selects_image(tmp_path):
    image_path = tmp_path / "selected.png"
    image_path.touch()

    opened, event = _drop([str(image_path)])

    assert opened == [(str(tmp_path), str(image_path))]
    assert event.accepted is True
    assert event.ignored is False


def test_drop_rejects_unsupported_type(tmp_path):
    unsupported = tmp_path / "notes.txt"
    unsupported.touch()
    opened, event = _drop([str(unsupported)])
    assert opened == []
    assert event.accepted is False and event.ignored is True


def test_drop_cancelled_by_user_does_not_open(tmp_path):
    opened, event = _drop([str(tmp_path)], may_continue=False)
    assert opened == []
    assert event.accepted is False and event.ignored is True
