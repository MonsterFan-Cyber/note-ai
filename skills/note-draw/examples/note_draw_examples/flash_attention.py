"""Atlas adapter for the engineering-level FlashAttention example.

Re-exports ``flash`` (and the CPU reference helpers) so ``scripts/draw.py`` and the
unit tests can treat ``ai04`` as an atlas case. The figures and the separate
``pseudocode.md`` deliverable are implemented once in
``engineering/flash_attention.py``; this module only forwards, so there is no
duplicated implementation here.
"""
from engineering.flash_attention import *
