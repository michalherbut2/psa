"""Default values shared across modules.

The priority bounds are domain invariants; the generation values are defaults
for synthetic instances.
"""

PRIORITY_MIN: int = 1
PRIORITY_MAX: int = 5

CPU_CAPACITY_MIN: float = 4.0
CPU_CAPACITY_MAX: float = 16.0
RAM_CAPACITY_MIN: float = 8192.0
RAM_CAPACITY_MAX: float = 32768.0
OVERSUBSCRIPTION_FACTOR: float = 1.4
