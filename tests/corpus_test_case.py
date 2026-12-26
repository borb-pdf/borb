"""Run and report benchmarks on first-page PDFs from the borb corpus."""

import contextlib
import io
import pathlib
from time import perf_counter

from tests.test_case import TestCase


class CorpusTestCase(TestCase):
    """Provide shared corpus selection, timing, and outcome reporting."""

    # fmt: off
    __CORPUS_DIR: pathlib.Path = pathlib.Path("/home/joris-schellekens/Code/borb-pdf-corpus")
    __FIRST_PAGE_DIR: pathlib.Path = __CORPUS_DIR / "first-page-pdf"
    __KNOWN_EXCEPTIONS = [
        '0025.pdf',
        '0046.pdf',
        '0051.pdf',
        '0135.pdf',
        '0166.pdf',
        '0237.pdf',
    ]
    # fmt: on

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def _display_progress(completed: int, total: int) -> None:
        """Draw a progress bar for the corpus run."""
        width = 24
        fraction = completed / total if total else 1.0
        full, partial = divmod(int(fraction * width * 8), 8)
        tip = "▏▎▍▌▋▊▉"[partial - 1] if partial else ""
        bar = "█" * full + tip + "░" * (width - full - len(tip))
        done = completed == total
        marker = "✓" if done else "›"
        digits = len(str(total))

        print(
            f"\r  {marker}  │{bar}│  {fraction:6.1%}  ·  {completed:>{digits}}/{total}",
            end="\n" if done else "",
            flush=True,
        )

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Run the subclass's check on a single first-page PDF."""
        raise NotImplementedError()

    #
    # PUBLIC
    #

    def test_against_corpus(self) -> None:
        """Report outcomes for the selected first-page corpus PDFs."""
        pdf_files = sorted(
            path
            for path in CorpusTestCase.__FIRST_PAGE_DIR.glob("*.pdf")
            if path.is_file()
        )
        pdf_files = [
            x for x in pdf_files if x.name not in CorpusTestCase.__KNOWN_EXCEPTIONS
        ]
        pdf_files = pdf_files[:250]

        if not pdf_files:
            self.skipTest(f"No PDFs found in {CorpusTestCase.__FIRST_PAGE_DIR}")

        # count and time each execution
        passed = 0
        failed = 0
        timings: list[float] = []
        failures: list[str] = []
        for pdf_file in pdf_files:
            started = perf_counter()
            try:
                # suppress routine output from the individual PDF test
                with contextlib.redirect_stdout(io.StringIO()):
                    result = self._test_against_file(pdf_file)
                if result:
                    passed += 1
                else:
                    failures.append(pdf_file.name)
                    failed += 1
            except Exception as error:
                failures.append(f"{pdf_file.name} ({type(error).__name__})")
                failed += 1
            finally:
                timings.append(perf_counter() - started)
                CorpusTestCase._display_progress(
                    completed=passed + failed, total=len(pdf_files)
                )

        # output
        attempted: int = passed + failed
        print(f"Passed: {passed}, {passed / attempted:.1%}")
        print(f"Failed: {failed}, {failed / attempted:.1%}")
        if failures:
            print("Failed files: " + ", ".join(failures))
        print("Timing:")
        print(f"  -Min: {min(timings):.3f} seconds")
        print(f"  -Avg: {sum(timings) / len(timings):.3f} seconds")
        print(f"  -Max: {max(timings):.3f} seconds")
