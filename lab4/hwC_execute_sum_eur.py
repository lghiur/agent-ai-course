from concurrent.futures import ThreadPoolExecutor


def sum_eur(amounts: list[float]) -> str:
    """Adds up a list of EUR amounts exactly and returns the total. Use it for every total of prices.

    Args:
        amounts: The EUR amounts to add, e.g. [142, 288].
    """
    total = round(sum(amounts), 2)
    return json.dumps({"total_eur": total})


def is_ready(step, results):
    for arg in step.args:
        for ref in REF.findall(arg.value):
            if ref[1:] not in results:
                return False
    return True


def execute(plan: Plan, parallel: bool) -> dict[str, str]:
    results = {}
    pending = list(plan.steps)

    while pending:
        ready = []
        for step in pending:
            if is_ready(step, results):
                ready.append(step)
        if not ready:
            ready = [pending[0]]

        def run_one(step):
            return run_step(step, results)

        if parallel:
            with ThreadPoolExecutor() as pool:
                outputs = list(pool.map(run_one, ready))
        else:
            outputs = []
            for step in ready:
                outputs.append(run_one(step))

        for i in range(len(ready)):
            results[ready[i].id] = outputs[i]
            pending.remove(ready[i])

    return results
