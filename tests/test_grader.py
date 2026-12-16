"""Exercise the real C compiler and local sandbox. Use unittest discovery."""

import json
import unittest
from unittest.mock import patch

import grader


class GraderTests(unittest.TestCase):
    def test_function_harness_and_reproducible_cases(self):
        source = "int add(int a, int b) { return a + b; }"
        harness = r"""
        #include <stdio.h>
        int main(void) {
            int x, y;
            if (scanf("%d %d", &x, &y) != 2) return 1;
            printf("  %d  \r\n", add(x, y));
            return 0;
        }
        """
        cases = [("positive", "3 4", "7"), ("cancel", "7 -7", "0\n")]
        r = grader.grade(source, cases, harness)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["total"], r["passed"])
        self.assertEqual(json.loads(json.dumps(r)), r)
        self.assertEqual(r["results"][1]["actual"], "  0  \r\n")

    def test_first_mismatch_catches_clamping_bug(self):
        source = r"""
        #include <stdio.h>
        int main(void){
            int occupied = 0, change;
            while (scanf("%d", &change) == 1) {
                occupied += change;
                if (occupied > 100) occupied = 100;
            }
            printf("%d\n", occupied);
            return 0;
        }
        """
        cases = [("normal", "12 8", "20"), ("rejected", "70 40 -20", "50"), ("empty", "", "0")]
        r = grader.grade(source, cases)
        self.assertFalse(r["ok"])
        self.assertEqual(r["passed"], 1)
        self.assertEqual(len(r["results"]), 2)
        bad = r["results"][-1]
        self.assertEqual((bad["label"], bad["input"], bad["actual"]), ("rejected", "70 40 -20", "80\n"))
        self.assertIn("mismatch", bad["reason"])

    def test_inner_spaces_matter(self):
        source = r'#include <stdio.h>' + '\nint main(void){ puts("1  2"); }'
        r = grader.grade(source, [("spaces", "", "1 2")])
        self.assertFalse(r["ok"])
        self.assertIn("mismatch", r["results"][0]["reason"])

    def test_empty_input_and_eof(self):
        source = '#include <stdio.h>\nint main(void){ return getchar() != EOF; }'
        r = grader.grade(source, [("empty", "", "")])
        self.assertTrue(r["ok"], r)

    def test_broken_sources(self):
        for source in ["this is invalid", "int main(void){int unused;return 0;}"]:
            with self.subTest(source=source):
                r = grader.grade(source, [("empty", "", "")])
                self.assertFalse(r["ok"])
                self.assertIn("failed", r["error"])
                self.assertIn("solution.c", r["diagnostics"])
                self.assertEqual(r["results"], [])

    def test_empty_or_unusable_exercise_never_passes(self):
        for source, cases in [("", [("e", "", "")]), ("int main(void){}", []),
                              ("a" * 140_000, [("e", "", "")]), ("\ud800", [("e", "", "")])]:
            r = grader.grade(source, cases)
            self.assertFalse(r["ok"])
            self.assertTrue(r["error"])
            self.assertEqual(r["results"], [])

    def test_cannot_silently_bypass_missing_runner(self):
        with patch.object(grader, "_TOOLCHAIN", ("/absent", "/usr/bin/prlimit", "/usr/bin/gcc")):
            r = grader.grade("int main(void){return 0;}", [("empty", "", "")])
        self.assertFalse(r["ok"])
        self.assertIn("Bubblewrap", r["error"])

    def test_fault_loop_output_and_nonzero_exit(self):
        for text, symptom in [
            ("#include <stdlib.h>\nint main(void){abort();}", "SIGABRT"),
            ("int main(void){for(;;){}}", "Time limit"),
            ("#include <unistd.h>\nint main(void){sleep(30);}", "Time limit"),
            ('#include <stdio.h>\nint main(void){for(;;) puts("again");}', "Output limit"),
            ('#include <stdio.h>\nint main(void){for(;;) fputs("again",stderr);}', "Output limit"),
            ("int main(void){return 3;}", "status 3"),
        ]:
            with self.subTest(symptom=symptom):
                r = grader.grade(text, [("empty", "", "")])
                self.assertFalse(r["ok"])
                self.assertIn(symptom, r["results"][0]["reason"])
                self.assertLess(len(r["diagnostics"]), 13000)
                self.assertLess(len(r["results"][0]["actual"]), 4500)

    def test_no_home_proc_or_writeable_cwd_and_bounded_resources(self):
        source = r"""
        #define _POSIX_C_SOURCE 200809L
        #include <stdio.h>
        #include <stdlib.h>
        #include <unistd.h>
        int main(void) {
            if (access("/home", F_OK) == 0 || access("/proc", F_OK) == 0) return 1;
            if (fopen("probe", "w")) return 2;
            if (malloc(256U * 1024 * 1024)) return 3;
            if (fork() != -1) return 4;
            return 0;
        }
        """
        r = grader.grade(source, [("sandbox", "", "")])
        self.assertTrue(r["ok"], r)


if __name__ == "__main__":
    unittest.main()
