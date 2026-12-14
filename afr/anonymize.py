"""Hide species and parameter names from the LLM (memorisation check).

The models come from well-known papers. With their original names
("MAPK_PP", "p53"...) the LLM might recognise a model. The anonymised agent
(`llm_anon`) sees neutral names instead: species sp1, sp2, ... and parameters
par1, par2, ... in model order. Everything the LLM reads is translated to the
neutral names, and everything it sends back (species to change or measure) is
translated to the real names before the program uses it. The lab, the fitter
and the scores never see the neutral names.
"""

from __future__ import annotations

import re


class Namer:
    def __init__(self, species: list[str], params: list[str]):
        self.real_to_anon = {s: f"sp{i + 1}" for i, s in enumerate(species)}
        self.real_to_anon.update({p: f"par{i + 1}" for i, p in enumerate(params)})
        clash = set(self.real_to_anon.values()) & set(self.real_to_anon)
        if clash:
            raise ValueError(f"neutral names clash with real names: {sorted(clash)}")
        self.anon_to_real = {v: k for k, v in self.real_to_anon.items()}
        self._re_real = self._pattern(self.real_to_anon)
        self._re_anon = self._pattern(self.anon_to_real)

    @staticmethod
    def _pattern(mapping: dict) -> re.Pattern:
        # whole names only (so "x" does not hit "x5" or "max"); longest first
        names = sorted(mapping, key=len, reverse=True)
        return re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(map(re.escape, names)) + r")(?![A-Za-z0-9_])")

    def _walk(self, x, mapping: dict, pattern: re.Pattern):
        if isinstance(x, dict):
            return {self._walk(k, mapping, pattern): self._walk(v, mapping, pattern)
                    for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [self._walk(v, mapping, pattern) for v in x]
        if isinstance(x, str):
            if x in mapping:
                return mapping[x]
            return pattern.sub(lambda m: mapping[m.group(1)], x)
        return x

    def anon(self, x):
        """Real names -> neutral names (everything shown to the LLM)."""
        return self._walk(x, self.real_to_anon, self._re_real)

    def real(self, x):
        """Neutral names -> real names (everything the LLM sends to the program)."""
        return self._walk(x, self.anon_to_real, self._re_anon)


class Identity:
    """Used when names are not hidden."""

    @staticmethod
    def anon(x):
        return x

    @staticmethod
    def real(x):
        return x
