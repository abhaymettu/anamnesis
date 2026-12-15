# Anamnesis credits

The implementation and fictional examples in this package are original. These projects and papers informed particular design choices.

| Files | Influence |
| --- | --- |
| [decision_view.py](src/anamnesis/decision_view.py) | Victor Taelin’s [UniiChat](https://github.com/VictorTaelin/UniiChat/tree/0500bf6a8ea4bf0ce047488562022b1b6532cc30) and [design note](https://gist.github.com/VictorTaelin/91837951a5ce5b38f341ec1ba1df6449) keep original messages available. [OptMem](https://github.com/VictorTaelin/OptMem/tree/1fb164cf39028047781f72ac3bb1e5a691c1dcb0) treats summaries as rebuildable. Here dependencies attach to changed fields. [Supersede](https://arxiv.org/abs/2606.27472) informed the historical cutoff. |
| [evidence_use.py](src/anamnesis/evidence_use.py) | [SciValidityBench](https://arxiv.org/abs/2610.34767) motivated pairs where one design detail changes the use of evidence. [Negative knowledge](https://arxiv.org/abs/2606.21024) motivated retaining failure conditions and a reason to retry. |
| [support_graph.py](src/anamnesis/support_graph.py) | [Adapton](https://matthewhammer.org/adapton/adapton-pldi2014.pdf) motivated reading only reachable dependencies. Green, Karvounarakis and Tannen’s [Provenance Semirings](https://www.cs.ucdavis.edu/~green/papers/pods07.pdf) motivated distinguishing alternative and joint support. |
| [repair.py](src/anamnesis/repair.py) | Anthropic’s [The components of agent memory](https://www.anthropic.com/research/components-of-agent-memory) describes checking a mistaken note against the original transcript. Anamnesis lets a caller challenge a single reading and propagate the correction through recorded dependencies. |
| [Comparison](comparison/README.md) and [tests](tests) | [MINTEval](https://arxiv.org/abs/2605.18565) informed the old decision and intervening updates. All inputs and expected results here are newly written. These checks do not reproduce a published benchmark. |

The distribution contains no upstream code, prompts, assets, benchmark cases or model outputs.
