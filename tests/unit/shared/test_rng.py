"""Behaviour of the seeded random generator helpers."""

import numpy
import pytest

from binpack.shared.rng import make_rng, seed_sequence

SEED = 1234
OTHER_SEED = 5678
DRAW_COUNT = 10


def draws(generator: numpy.random.Generator) -> numpy.ndarray:
    """Return a fixed-length draw that fingerprints the generator's stream."""
    return generator.random(DRAW_COUNT)


def test_make_rng_reproduces_the_same_stream() -> None:
    first = draws(make_rng(SEED))
    second = draws(make_rng(SEED))

    assert numpy.array_equal(first, second)


def test_make_rng_separates_different_seeds() -> None:
    first = draws(make_rng(SEED))
    second = draws(make_rng(OTHER_SEED))

    assert not numpy.array_equal(first, second)


def test_seed_sequence_returns_the_requested_count() -> None:
    generators = seed_sequence(SEED, 3)

    assert len(generators) == 3
    assert all(isinstance(generator, numpy.random.Generator) for generator in generators)


def test_seed_sequence_reproduces_the_same_streams() -> None:
    first = [draws(generator) for generator in seed_sequence(SEED, 3)]
    second = [draws(generator) for generator in seed_sequence(SEED, 3)]

    assert all(numpy.array_equal(left, right) for left, right in zip(first, second, strict=True))


def test_seed_sequence_children_are_independent() -> None:
    first, second = seed_sequence(SEED, 2)

    assert not numpy.array_equal(draws(first), draws(second))


def test_seed_sequence_of_zero_returns_an_empty_tuple() -> None:
    assert seed_sequence(SEED, 0) == ()


def test_seed_sequence_rejects_a_negative_count() -> None:
    with pytest.raises(ValueError):
        seed_sequence(SEED, -1)
