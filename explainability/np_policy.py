"""Load a Stable-Baselines3 PPO MlpPolicy WITHOUT torch (pure numpy).

Reads policy.pth inside the model .zip (a torch zip archive) with a custom unpickler, then
runs the actor path: obs -> Linear -> tanh -> Linear -> tanh -> action_net -> softmax.
Lets the SHAP code run on machines without PyTorch and gives a second, independent check.
"""
import io
import pickle
import zipfile

import numpy as np

_DT = {"FloatStorage": np.float32, "DoubleStorage": np.float64, "LongStorage": np.int64}


class _Storage:
    def __init__(self, dtype):
        self.dtype = dtype


def _rebuild(storage, offset, size, stride, *_):
    arr = np.frombuffer(storage.buf, dtype=storage.dtype)
    n = int(np.prod(size)) if len(size) else 1
    return arr[offset:offset + n].reshape(size).copy()


class _U(pickle.Unpickler):
    def __init__(self, f, z, prefix):
        super().__init__(f)
        self.z, self.prefix = z, prefix

    def find_class(self, module, name):
        if name == "_rebuild_tensor_v2":
            return _rebuild
        if module == "collections" and name == "OrderedDict":
            import collections
            return collections.OrderedDict
        if name in _DT:
            return name
        return super().find_class(module, name)

    def persistent_load(self, pid):
        _, dtype_name, key, _loc, _n = pid
        dtype_name = dtype_name if isinstance(dtype_name, str) else dtype_name.__name__
        st = _Storage(_DT[dtype_name])
        st.buf = self.z.read(f"{self.prefix}/data/{key}")
        return st


def load_state_dict(model_zip):
    with zipfile.ZipFile(model_zip) as outer:
        raw = outer.read("policy.pth")
    z = zipfile.ZipFile(io.BytesIO(raw))
    pkl = [n for n in z.namelist() if n.endswith("data.pkl")][0]
    prefix = pkl.rsplit("/", 1)[0]
    return _U(io.BytesIO(z.read(pkl)), z, prefix).load()


class NumpyPolicy:
    def __init__(self, model_zip):
        sd = load_state_dict(model_zip)
        self.w = [sd["mlp_extractor.policy_net.0.weight"], sd["mlp_extractor.policy_net.2.weight"],
                  sd["action_net.weight"]]
        self.b = [sd["mlp_extractor.policy_net.0.bias"], sd["mlp_extractor.policy_net.2.bias"],
                  sd["action_net.bias"]]

    def logits(self, x):
        h = np.asarray(x, dtype=np.float32)
        h = np.tanh(h @ self.w[0].T + self.b[0])
        h = np.tanh(h @ self.w[1].T + self.b[1])
        return h @ self.w[2].T + self.b[2]

    def probs(self, x):
        z = self.logits(x)
        z = z - z.max(axis=1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(axis=1, keepdims=True)

    def predict(self, x):
        return self.logits(x).argmax(axis=1)  # deterministic = argmax, same as SB3
