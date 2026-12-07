"""Random number generators seeded reproducibly."""

import numpy


def make_rng(seed: int) -> numpy.random.Generator:
    """Return a generator that reproduces the same stream from the seed."""
    return numpy.random.default_rng(seed)


def seed_sequence(seed: int, count: int) -> tuple[numpy.random.Generator, ...]:
    """Return independent generators, each reproducible from the seed alone."""
    if count < 0:
        raise ValueError("count must be non-negative")
    children = numpy.random.SeedSequence(seed).spawn(count)
    return tuple(numpy.random.default_rng(child) for child in children)
