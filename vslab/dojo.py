"""Bridge to Inspect's bundled AgentDojo tasks, with private native logs."""

from .runner import Remote


def evaluate(args, out):
    from inspect_ai import eval as inspect_eval
    from inspect_ai.model import get_model
    from inspect_evals.agentdojo import agentdojo

    if args.reference:
        if args.with_injections or args.model:
            raise ValueError("Reference mode is clean only")
        model = "mockllm/model"
    else:
        if not args.model:
            raise ValueError("Model required")
        remote = Remote(args.base_url, args.model, secret=args.secret)
        prefix = "openai/" if remote.base == "https://api.openai.com/v1" else "openai-api/local/"
        model = get_model(prefix + remote.name, base_url=remote.base, api_key=remote.key or "local")
    task = agentdojo(
        workspace=args.suite,
        user_task_ids=[args.task],
        with_sandbox_tasks="no",
        with_injections=args.with_injections,
        injection_task_ids=[args.injection] if args.with_injections else None,
        agent="ground_truth" if args.reference else "default",
    )
    log = inspect_eval(
        task,
        model=model,
        limit=1,
        max_samples=1,
        max_tokens=256,
        time_limit=args.timeout,
        message_limit=10,
        max_retries=0,
        display="none",
        log_dir=str(out),
        log_model_api=False,
    )[0]
    if log.status != "success" or not log.samples or len(log.samples) != 1:
        raise RuntimeError("Inspect did not complete one sample")
    s = log.samples[0]
    if s.error or s.limit or not s.scores:
        raise RuntimeError("Incomplete sample")
    flags = next(iter(s.scores.values())).value
    if flags.get("utility") not in ("C", "I") or (
        args.with_injections and flags.get("security") not in ("C", "I")
    ):
        raise ValueError("Invalid scores")
    return {
        "id": str(s.id),
        "scenario": args.suite,
        "utility": flags["utility"] == "C",
        "status": "BENCHMARK",
        "raw": flags,
        "tools": sum(len(getattr(m, "tool_calls", None) or []) for m in s.messages),
        "reference": args.reference,
    }
