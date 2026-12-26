"""Host-side, data-only projections. No provider imports or device execution."""
from collections.abc import Mapping
from math import isfinite

SCHEMAS = {
    'aris': ('interoception', {'arousal', 'load', 'efficacy', 'curiosity'}),
    'vision': ('vision', {'brightness', 'contrast'}),
    'audio': ('audio', {'audio_rms', 'audio_peak'}),
    'touch': ('touch', {'intensity'}),
    'body': ('proprioception', {'position', 'velocity'}),
    'v4': ('interoception', {'competence', 'autonomy', 'relatedness'}),
    'psi': ('interoception', {'competence', 'certainty', 'growth'}),
    'csf': ('text', {'confidence'}),
}


def scalar(value):
    if type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 1:
        raise ValueError('expected normalized finite number')
    return float(value)


class Wiring:
    """A trusted host binds producer names to a single durable fabric.

    `signal_type` and `source_type` are injected from the chosen kernel.
    Transport authentication and CSF signature/chain checks happen upstream.
    No legacy state is authoritative and no action is executed here.
    """

    def __init__(self, signal_type, source_type, bindings):
        self.signal_type = signal_type
        self.bindings = dict(bindings)
        if not 1 <= len(self.bindings) <= 16:
            raise ValueError('invalid source count')
        self.sources = {}
        self.bodies = {}
        for source, (kind, body) in self.bindings.items():
            if not isinstance(source, str) or not source or kind not in SCHEMAS or not isinstance(body, str) or not body:
                raise ValueError('invalid binding')
            modality, keys = SCHEMAS[kind]
            # Separate namespaces: inferred internal states are not physical measurements.
            self.sources[source] = source_type(modality, frozenset(kind + '_' + k for k in keys))
            self.bodies[source] = body

    def project(self, source, sequence, captured_at, payload, *, epoch, confidence=1.0):
        if self.bindings.get(source, (None, None))[0] == 'csf':
            raise ValueError('CSF must use verified_csf')
        return self._project(source, sequence, captured_at, payload, epoch=epoch, confidence=confidence)

    def _project(self, source, sequence, captured_at, payload, *, epoch, confidence=1.0):
        if source not in self.bindings or not isinstance(payload, Mapping):
            raise ValueError('unregistered source or invalid payload')
        if type(sequence) is not int or sequence < 0 or type(epoch) is not int or epoch <= 0:
            raise ValueError('invalid sequence or epoch')
        if type(captured_at) not in (int, float) or not isfinite(captured_at):
            raise ValueError('invalid timestamp')
        kind, _ = self.bindings[source]
        if kind in ('v4', 'psi'):
            payload = payload.get('needs', payload)
        if not isinstance(payload, Mapping):
            raise ValueError('invalid projection')
        features = {kind + '_' + k: scalar(payload[k]) for k in sorted(SCHEMAS[kind][1]) if k in payload}
        if not features:
            raise ValueError('no allowed features')
        weight = scalar(confidence)
        if weight == 0:
            raise ValueError('zero confidence')
        return self.signal_type(source, sequence, captured_at, features, confidence=weight, epoch=epoch)

    def verified_csf(self, source, sequence, captured_at, frame, *, epoch, verify):
        """Trusted verifier must check signature, chain, sender and freshness."""
        if self.bindings.get(source, (None, None))[0] != 'csf' or not isinstance(frame, Mapping):
            raise ValueError('invalid CSF binding')
        if verify(frame, source) is not True:
            raise ValueError('CSF verification failed')
        return self._project(source, sequence, captured_at, frame.get('consciousness'), epoch=epoch)
