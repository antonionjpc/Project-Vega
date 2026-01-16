"""Collection of Class Mixins"""

import rpw

# from rpw import revit, db, DB # Fixes Circular Import
from rpw.exceptions import RpwCoerceError
from rpw.utils.logger import deprecate_warning


class ByNameCollectMixin:
    """Add name lookup helpers for collectible wrappers."""

    @property
    def name(self):
        """Return the wrapped object's Name attribute."""
        return self._revit_object.Name

    @classmethod
    def by_name(cls, name):
        """Instantiate by name using the class collect() helper."""
        e = cls.collect(where=lambda e: e.name.lower() == name.lower()).get_first()
        if e:
            return e
        raise RpwCoerceError("by_name({})".format(name), cls)

    @classmethod
    def by_name_or_element_ref(cls, reference):
        """Instantiate from a name, Element, or ElementId reference."""
        if isinstance(reference, str):
            return cls.by_name(reference)
        elif isinstance(reference, rpw.DB.ElementId):
            return rpw.db.Element.from_id(reference)
        else:
            return cls(reference)


class CategoryMixin:
    """Add category and get_category helpers for wrapped elements."""

    @property
    def _category(self):
        """Default Category accessor; override on wrappers as needed."""
        return self._revit_object.Category

    @property
    def category(self):
        """Return wrapped ``DB.Category`` (deprecated; use get_category)."""
        deprecate_warning(".category", "get_category()")
        return rpw.db.Category(self._category)

    def get_category(self, wrapped=True):
        """Return category, wrapped by default."""
        return rpw.db.Category(self._category) if wrapped else self._category
