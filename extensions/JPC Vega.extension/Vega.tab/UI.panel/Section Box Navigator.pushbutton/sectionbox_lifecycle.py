"""Lifecycle guards for deferred modeless Section Box Navigator callbacks."""


class ActionLifecycle(object):
    """Reject queued work after a form closes or its Revit context changes."""

    def __init__(self):
        self._generation = 0
        self._closed = False

    def capture(self, document, view):
        """Capture the current document and view for a deferred callback."""
        return self._generation, document, view

    def close(self):
        """Invalidate every token captured before the form closed."""
        self._closed = True
        self._generation += 1

    def accepts(self, token, current_document, current_view):
        """Return whether a callback still targets its original live context."""
        if self._closed or token is None:
            return False

        generation, document, view = token
        if generation != self._generation:
            return False
        if not _is_valid(document) or not _is_valid(view):
            return False
        if not _same_object(document, current_document):
            return False
        if not _same_object(view, current_view):
            return False

        try:
            view_document = view.Document
        except Exception:
            view_document = document
        return _same_object(document, view_document)


def _is_valid(api_object):
    if api_object is None:
        return False
    try:
        return bool(api_object.IsValidObject)
    except AttributeError:
        return True
    except Exception:
        return False


def _same_object(left, right):
    if left is None or right is None:
        return False
    if left is right:
        return True
    try:
        return bool(left == right)
    except Exception:
        return False
