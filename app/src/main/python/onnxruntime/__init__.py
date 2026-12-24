"""Tiny Voca Fast for Android: the part of onnxruntime's Python API the front ends use (the Russian
stress model, the Arabic CATT diacritizer), answered by ONNX Runtime for Android (Java) through org.tinyvoca.fast.PyOrt."""
import numpy as np
from java import jarray, jbyte, jclass, jint, jlong

_PyOrt = jclass("org.tinyvoca.fast.PyOrt")
_String = jclass("java.lang.String")


class Stopped(BaseException):
    """The phrase was stopped. Not an Exception: the front ends must not try again with a smaller part of the text."""


class SessionOptions:
    def __init__(self):
        self.intra_op_num_threads = 1
        self.inter_op_num_threads = 1
        self.log_severity_level = 3


class _Arg:
    def __init__(self, name):
        self.name = name


class InferenceSession:
    def __init__(self, model, sess_options=None, providers=None, **_):
        threads = getattr(sess_options, "intra_op_num_threads", 1) or 1
        if isinstance(model, (bytes, bytearray)):
            self._session = _PyOrt.create(bytes(model), threads)
        else:
            self._session = _PyOrt.createFromPath(str(model), threads)
        self._inputs = [_Arg(n) for n in _PyOrt.inputNames(self._session)]
        self._outputs = [_Arg(n) for n in _PyOrt.outputNames(self._session)]

    def get_inputs(self):
        return self._inputs

    def get_outputs(self):
        return self._outputs

    def run(self, output_names, feed, run_options=None):
        names = list(feed)
        kinds, data, shapes = [], [], []
        for name in names:
            array = np.asarray(feed[name])
            shapes.append(jarray(jlong)([int(s) for s in array.shape]))
            if array.dtype == np.bool_:
                kinds.append(2); array = np.ascontiguousarray(array, dtype=np.bool_)
            elif array.dtype.kind in "iub":
                kinds.append(0); array = np.ascontiguousarray(array, dtype=np.int64)
            else:
                kinds.append(1); array = np.ascontiguousarray(array, dtype=np.float32)
            data.append(jarray(jbyte)(array.tobytes()))
        wanted = list(output_names) if output_names else [o.name for o in self._outputs]
        try:
            result = _PyOrt.run(self._session, jarray(_String)(names), jarray(jint)(kinds),
                                jarray(jarray(jbyte))(data), jarray(jarray(jlong))(shapes), jarray(_String)(wanted))
        except Exception:
            if _PyOrt.isStopped():
                raise Stopped() from None
            raise
        out = []
        for i in range(len(wanted)):
            raw, shape = result[2 * i], result[2 * i + 1]
            out.append(np.frombuffer(bytes(raw), dtype=np.float32).reshape([int(s) for s in shape]))
        return out
