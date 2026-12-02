"""Run the PyTorch preview exercise with local, deterministic inputs."""

import ctypes
import errno
from pathlib import Path
import resource
import sys
import traceback


def restrict_worker(output_limit):
    resource.setrlimit(resource.RLIMIT_FSIZE, (output_limit, output_limit))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    # The HTTP listener needs a socket. Only the exercise process and its
    # descendants get this stricter filter.
    seccomp = ctypes.CDLL("libseccomp.so.2")
    seccomp.seccomp_init.argtypes = [ctypes.c_uint32]
    seccomp.seccomp_init.restype = ctypes.c_void_p
    seccomp.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    seccomp.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    seccomp.seccomp_load.argtypes = [ctypes.c_void_p]
    seccomp.seccomp_release.argtypes = [ctypes.c_void_p]
    seccomp.seccomp_release.restype = None
    allow = 0x7FFF0000  # SCMP_ACT_ALLOW
    deny = 0x00050000 | errno.EPERM  # SCMP_ACT_ERRNO(EPERM)
    context = seccomp.seccomp_init(allow)
    if not context:
        raise RuntimeError("The local exercise restrictions could not be initialized.")
    try:
        # Keep child processes in the group that the runner terminates.
        blocked = (
            b"socket", b"socketpair", b"io_uring_setup", b"setsid", b"setpgid",
            b"kill", b"tkill", b"tgkill", b"rt_sigqueueinfo", b"rt_tgsigqueueinfo",
            b"ptrace", b"process_vm_readv", b"process_vm_writev", b"pidfd_getfd", b"pidfd_send_signal",
        )
        for name in blocked:
            number = seccomp.seccomp_syscall_resolve_name(name)
            if number < 0 or seccomp.seccomp_rule_add(context, deny, number, 0) != 0:
                raise RuntimeError("The local exercise restrictions could not be prepared.")
        if seccomp.seccomp_load(context) != 0:
            raise RuntimeError("The local exercise restrictions could not be applied.")
    finally:
        seccomp.seccomp_release(context)


def evaluate(mode, source):
    import torch

    torch.set_num_threads(1)
    namespace = {"__name__": "__main__"}
    exec(compile(source.read_text(encoding="utf-8"), "main.py", "exec"), namespace)
    loss = namespace.get("mean_squared_error")
    if not callable(loss):
        raise AssertionError("Define mean_squared_error(predictions, targets).")

    sample = torch.tensor([1.0, 2.0, 4.0])
    targets = torch.tensor([0.0, 2.0, 1.0])
    if mode == "run":
        result = loss(sample, targets)
        print(f"PyTorch {torch.__version__} · CPU")
        print(f"Predictions: {sample.tolist()}")
        print(f"Targets:     {targets.tolist()}")
        print(f"Your loss:   {result}")
        return

    result = loss(sample, targets)
    assert isinstance(result, torch.Tensor) and result.ndim == 0, "Return a scalar tensor."
    assert torch.allclose(result, torch.tensor(10.0 / 3.0)), "Average the squared errors."
    print("PASS · Scalar tensor and expected loss")

    same = torch.tensor([[2.0, -3.0], [1.0, 0.0]])
    assert torch.allclose(loss(same, same), torch.tensor(0.0)), "Equal inputs should give zero loss."
    print("PASS · Zero loss for equal inputs")

    predictions = torch.tensor([[0.0, 3.0], [2.0, 1.0]], requires_grad=True)
    targets = torch.tensor([[2.0, 1.0], [2.0, 5.0]])
    result = loss(predictions, targets)
    assert torch.allclose(result, torch.tensor(6.0)), "Average across all entries, including multidimensional inputs."
    assert result.requires_grad, "Keep the computation connected to the prediction tensor."
    result.backward()
    expected = torch.tensor([[-1.0, 1.0], [0.0, -2.0]])
    assert torch.allclose(predictions.grad, expected), "The gradient should be 2 * (predictions - targets) / predictions.numel()."
    print("PASS · Multiple dimensions and autograd")


def main():
    mode, source, output_limit = sys.argv[1:]
    try:
        restrict_worker(int(output_limit))
        evaluate(mode, Path(source))
    except BaseException:
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
