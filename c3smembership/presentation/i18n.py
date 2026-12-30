# -*- coding: utf-8 -*-
"""Tools for user interface internationalization.

This package contains the translator factory "_" as well as the ZPT_RENDERER
factory for deform forms.
"""

from importlib.resources import files

from translationstring import TranslationStringFactory
from pyramid.i18n import (
    get_localizer,
)
from pyramid.threadlocal import get_current_request
import deform


_ = TranslationStringFactory('c3smembership')


def translator(term):
    """
    Template translator.
    """
    return get_localizer(get_current_request()).translate(term)

MY_TEMPLATE_DIR = str(files('c3smembership') / 'templates')
MEMBERSHIP_DEFORM_TEMPLATES = str(
    files('c3smembership') / 'presentation' / 'templates' / 'deform')
DEFORM_TEMPLATE_DIR = str(files('deform') / 'templates')

ZPT_RENDERER = deform.ZPTRendererFactory(
    [
        MEMBERSHIP_DEFORM_TEMPLATES,
        MY_TEMPLATE_DIR,
        DEFORM_TEMPLATE_DIR,
    ],
    translator=translator,
)
