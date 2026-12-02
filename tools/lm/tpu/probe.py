# فحص عتاد TPU على Kaggle: أي أطر متاحة (jax / torch_xla / tensorflow)، وكم جهازًا، وسرعة ضرب مصفوفات فعلية. يطبع فقط؛ لا يدرّب.
import sys, time, subprocess, importlib
print('python', sys.version.split()[0], flush=True)
print(subprocess.run('ls /dev | grep -iE "accel|vfio|tpu|nvidia" ; env | grep -iE "tpu|accel|kaggle_(accel|kernel)|xla" | cut -c1-120; nproc; free -g | head -2; pip list 2>/dev/null | grep -iE "libtpu|tpu"', shell=True, capture_output=True, text=True).stdout, flush=True)
print(subprocess.run('pip list 2>/dev/null | grep -iE "^(jax|jaxlib|libtpu|torch|torch-xla|torch_xla|tensorflow|flax|optax|keras)"', shell=True, capture_output=True, text=True).stdout, flush=True)
for m in ('jax', 'torch_xla', 'tensorflow'):
    try:
        mod = importlib.import_module(m); print(m, 'OK', getattr(mod, '__version__', '?'), flush=True)
    except Exception as e: print(m, 'غير متاح:', repr(e)[:160], flush=True)
try:
    import jax, jax.numpy as jnp
    ds = jax.devices(); print('jax devices', len(ds), [str(d) for d in ds][:8], flush=True)
    n = 4096; a = jnp.ones((n, n), jnp.bfloat16); f = jax.jit(lambda x: x @ x); f(a).block_until_ready()
    t = time.time(); k = 20
    for _ in range(k): r = f(a)
    r.block_until_ready(); dt = time.time() - t; print('bf16 matmul TFLOPs (جهاز واحد):', round(2 * n ** 3 * k / dt / 1e12, 1), flush=True)
except Exception as e: print('jax تعذّر:', repr(e)[:300], flush=True)
try:
    import torch_xla.core.xla_model as xm, torch
    d = xm.xla_device(); x = torch.ones(2048, 2048, device=d); print('torch_xla device', d, float((x @ x).sum().item()), flush=True)
except Exception as e: print('torch_xla تعذّر:', repr(e)[:300], flush=True)
