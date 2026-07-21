"""
Combined test runner — everything added on Days 9 through 12, in one file.

Run with:
    python test_all.py

This just imports every test_* function from the day-specific files and
runs them all in sequence with one pass/fail summary at the end. The
day-specific files still exist (test_day9.py, test_day10_integration.py,
test_day11.py, test_day12.py) if you ever want to isolate which day
something broke in, but for normal day-to-day use this is the one file to
run.
"""
import importlib

MODULES = [
    "test_day9",
    "test_day10_integration",
    "test_day11",
    "test_day12",
]


def main():
    passed = 0
    failed = 0
    failures = []

    for module_name in MODULES:
        module = importlib.import_module(module_name)
        test_fns = [
            getattr(module, name)
            for name in dir(module)
            if name.startswith("test_") and callable(getattr(module, name))
        ]
        print(f"\n=== {module_name} ({len(test_fns)} tests) ===")
        for fn in test_fns:
            label = f"{module_name}.{fn.__name__}"
            try:
                fn()
                print(f"  PASS  {fn.__name__}")
                passed += 1
            except AssertionError as e:
                print(f"  FAIL  {fn.__name__} — {e}")
                failed += 1
                failures.append(label)
            except Exception as e:
                print(f"  ERROR {fn.__name__} — {type(e).__name__}: {e}")
                failed += 1
                failures.append(label)

    total = passed + failed
    print(f"\n{'=' * 50}")
    print(f"TOTAL: {passed}/{total} passed")
    if failures:
        print("\nFailed:")
        for f in failures:
            print(f"  - {f}")
    print("=" * 50)


if __name__ == "__main__":
    main()
