"""Type casting utilities for common Revit objects."""

import rpw
from rpw import revit, DB
from rpw.base import BaseObjectWrapper
from rpw.db.builtins import BicEnum
from rpw.utils.dotnet import List
from rpw.exceptions import RpwTypeError


def to_element_id(element_reference):
    """Coerce an element reference (Element/Id/int) to ElementId."""
    if hasattr(element_reference, "Id"):
        element_id = element_reference.Id
    elif isinstance(element_reference, DB.Reference):
        element_id = element_reference.ElementId
    elif isinstance(element_reference, int):
        element_id = DB.ElementId(element_reference)
    elif isinstance(element_reference, DB.ElementId):
        element_id = element_reference
    elif element_reference == DB.ElementId.InvalidElementId:
        element_id = element_reference
    else:
        raise RpwTypeError("Element, ElementId, or int", type(element_reference))
    return element_id


def to_element_ids(element_references):
    """Coerce an element or iterable of elements into a list of ElementIds."""
    element_references = to_iterable(element_references)
    return [to_element_id(e_ref) for e_ref in element_references]


# TODO: Add case to unwrap rpw elements
def to_element(element_reference, doc=revit.doc):
    """Return a single DB.Element from an element reference."""
    if isinstance(element_reference, DB.Element):
        element = element_reference
    elif isinstance(element_reference, DB.ElementId):
        element = doc.GetElement(element_reference)
    elif isinstance(element_reference, DB.Reference):
        element = doc.GetElement(element_reference)
    elif isinstance(element_reference, int):
        element = doc.GetElement(DB.ElementId(element_reference))
    elif hasattr(element_reference, "unwrap"):
        element = element_reference.unwrap()
    else:
        raise RpwTypeError("Element, ElementId, or int", type(element_reference))
    return element


def to_elements(element_references, doc=revit.doc):
    """Coerce element references into DB.Elements; accepts single or list."""
    element_references = to_iterable(element_references)
    return [to_element(e_ref) for e_ref in element_references]


def to_class(class_reference):
    """Coerce a class reference (type or name) to a class type."""
    if isinstance(class_reference, str):
        return getattr(DB, class_reference)
    if isinstance(class_reference, type):
        return class_reference
    raise RpwTypeError("Class Type, Class Type Name", type(class_reference))


def to_category(category_reference, fuzzy=True):
    """Coerce category reference (name/id/BuiltInCategory) to BuiltInCategory."""
    if isinstance(category_reference, DB.BuiltInCategory):
        return category_reference
    if isinstance(category_reference, str):
        if fuzzy:
            return BicEnum.fuzzy_get(category_reference)
        else:
            return BicEnum.get(category_reference)
    if isinstance(category_reference, DB.ElementId):
        return BicEnum.from_category_id(category_reference)
    raise RpwTypeError("Category Type, Category Type Name", type(category_reference))


def to_category_id(category_reference, fuzzy=True):
    """Coerce category reference (name/id/BuiltInCategory) to CategoryId."""
    category_enum = to_category(category_reference)
    return DB.ElementId(category_enum)


def to_iterable(item_or_iterable):
    """Ensure input is iterable, wrapping scalars in a list."""
    if hasattr(item_or_iterable, "__iter__"):
        return item_or_iterable
    else:
        return [item_or_iterable]


def to_pascal_case(snake_str):
    """Convert snake_case to PascalCase."""
    components = snake_str.split("_")
    return "".join(x.title() for x in components)


# def dictioary_to_string(dictionary):
#     """ Makes a string with key:value pairs from a dictionary

#     >>> dictionary_to_string({'name': 'value'})
#     'name:value'
#     >>> dictionary_to_string({'name': 'value', 'id':5})
#     'name:value id:5'
#     """
#     return ' '.join(['{0}:{1}'.format(k, v) for k, v in dictionary.iteritems()])
