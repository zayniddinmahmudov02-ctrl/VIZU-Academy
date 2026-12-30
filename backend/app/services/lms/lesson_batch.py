"""One query for many lessons.

A level page computes every lesson of the level, and every per-lesson reader sent its own query for each of them (B2: 1 700 queries,
several seconds). Outside `batch()` the readers run their query for the one lesson, as before. Inside it the same query runs once for
all the lessons and each lesson gets its own rows, in the same order. What is selected and how it is scored stays in the readers."""

from collections import defaultdict
from contextlib import contextmanager

from sqlalchemy import func, select
from sqlalchemy.orm import Session

_KEY = "lesson_batch"


class _Batch:
    def __init__(self, lesson_ids):
        self.ids = list(lesson_ids)
        self.members = {str(i) for i in self.ids}
        self.cache: dict = {}


@contextmanager
def batch(db: Session, lesson_ids):
    """For read-only work over these lessons: rows written meanwhile are not seen."""
    previous = db.info.get(_KEY)
    db.info[_KEY] = _Batch(lesson_ids)
    try:
        yield
    finally:
        if previous is None:
            db.info.pop(_KEY, None)
        else:
            db.info[_KEY] = previous


def _of(db: Session, lesson_id) -> _Batch | None:
    found = db.info.get(_KEY)
    return found if found is not None and str(lesson_id) in found.members else None


def active(db: Session, lesson_id) -> bool:
    return _of(db, lesson_id) is not None


def shared(db: Session, key, lesson_id, load):
    """Something that is the same for every lesson of the batch (all of one student's rows): `load()` once. None outside a batch."""
    found = _of(db, lesson_id)
    if found is None:
        return None
    if key not in found.cache:
        found.cache[key] = load()
    return found.cache[key]


def rows(db: Session, key, statement, column, lesson_id, value=None) -> list:
    """The entities of `statement` (everything but the lesson condition) that belong to one lesson. `column` is its lesson id column,
    `key` names the statement together with its other parameters, `value` converts ids for a text column."""
    value = value or (lambda i: i)
    found = _of(db, lesson_id)
    if found is None:
        return list(db.scalars(statement.where(column == value(lesson_id))))
    grouped = found.cache.get(key)
    if grouped is None:
        grouped = found.cache[key] = defaultdict(list)
        for row in db.scalars(statement.where(column.in_([value(i) for i in found.ids]))):
            grouped[str(getattr(row, column.key))].append(row)
    return list(grouped.get(str(lesson_id), ()))


def _named(conditions) -> tuple:
    """The conditions with their values, as part of a cache key."""
    return tuple((str(c), repr(sorted(c.compile().params.items()))) for c in conditions)


def count(db: Session, model, lesson_id, *conditions) -> int:
    """How many rows of `model` one lesson has."""
    found = _of(db, lesson_id)
    if found is None:
        return db.scalar(select(func.count()).select_from(model).where(model.lesson_id == lesson_id, *conditions)) or 0
    key = ("count", model.__tablename__, _named(conditions))
    if key not in found.cache:
        query = select(model.lesson_id, func.count()).where(model.lesson_id.in_(found.ids), *conditions).group_by(model.lesson_id)
        found.cache[key] = {str(i): n for i, n in db.execute(query)}
    return found.cache[key].get(str(lesson_id), 0)


def grouped_count(db: Session, model, column, lesson_id, *conditions) -> dict:
    """{value of `column`: rows} of one lesson."""
    found = _of(db, lesson_id)
    if found is None:
        return dict(db.execute(select(column, func.count()).where(model.lesson_id == lesson_id, *conditions).group_by(column)).all())
    key = ("grouped", model.__tablename__, column.key, _named(conditions))
    if key not in found.cache:
        grouped = defaultdict(dict)
        query = select(model.lesson_id, column, func.count()).where(model.lesson_id.in_(found.ids), *conditions).group_by(model.lesson_id, column)
        for i, name, n in db.execute(query):
            grouped[str(i)][name] = n
        found.cache[key] = grouped
    return dict(found.cache[key].get(str(lesson_id), {}))
