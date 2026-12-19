import pathlib
from time import perf_counter

from tests.test_case import TestCase


class CorpusTestCase(TestCase):

    # fmt: off
    __CORPUS_DIR: pathlib.Path = pathlib.Path("/home/joris-schellekens/Code/borb-pdf-corpus")
    __FIRST_PAGE_DIR: pathlib.Path = __CORPUS_DIR / "first-page-pdf"
    __KNOWN_EXCEPTIONS = [
        '0025.pdf',
        '0046.pdf',
        '0051.pdf',
        '0135.pdf',
        '0166.pdf',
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
        raise NotImplementedError()

    #
    # PUBLIC
    #

    def test_against_corpus(self):
        """Run the per-file test on every first-page PDF in filename order."""
        pdf_files = sorted(
            path
            for path in CorpusTestCase.__FIRST_PAGE_DIR.glob("*.pdf")
            if path.is_file()
        )
        pdf_files = [
            x for x in pdf_files if x.name not in CorpusTestCase.__KNOWN_EXCEPTIONS
        ]
        pdf_files = pdf_files[:200]

        self.assertTrue(
            pdf_files, f"No PDFs found in {CorpusTestCase.__FIRST_PAGE_DIR}"
        )

        # count and time each execution
        passed = 0
        failed = 0
        timings: list[float] = []
        for pdf_file in pdf_files:
            started = perf_counter()
            try:
                if self._test_against_file(pdf_file):
                    passed += 1
                else:
                    failed += 1
            except:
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
        print("Timing :")
        print(f"  -Min: {min(timings):.3f} seconds")
        print(f"  -Avg: {sum(timings) / len(timings):.3f} seconds")
        print(f"  -Max: {max(timings):.3f} seconds")
