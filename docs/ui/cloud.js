const cloudReplay = {
  "diff": "--- a/python_programs/max_sublist_sum.py\n+++ b/python_programs/max_sublist_sum.py\n@@ -4,7 +4,7 @@\n     max_so_far = 0\n \n     for x in arr:\n-        max_ending_here = max_ending_here + x\n+        max_ending_here = max(0, max_ending_here + x)\n         max_so_far = max(max_so_far, max_ending_here)\n \n     return max_so_far\n",
  "runs": [
    {
      "sha": "4257f44b0ff1181dedaedee6a447e133219fcebf",
      "inference": "Local Qwen2.5-Coder 1.5B Q4_K_M",
      "ms": 149945,
      "agents": [
        [
          {
            "method": "Model proposal",
            "result": "0/9",
            "regressions": [
              "test_parallax_contract.py::test_row_3",
              "test_parallax_contract.py::test_row_5",
              "boundary/2",
              "boundary/3"
            ]
          },
          {
            "method": "Python expression search \u00b7 minimum maximum",
            "result": "0/9",
            "regressions": [
              "test_parallax_contract.py::test_row_3",
              "test_parallax_contract.py::test_row_5",
              "boundary/2",
              "boundary/3"
            ]
          }
        ],
        [
          {
            "method": "Model proposal",
            "result": "0/9",
            "regressions": [
              "test_parallax_contract.py::test_row_3",
              "test_parallax_contract.py::test_row_5",
              "boundary/2",
              "boundary/3"
            ]
          },
          {
            "method": "Python expression search \u00b7 lower bound at zero",
            "result": "9/9",
            "regressions": []
          }
        ]
      ],
      "base": "4/9",
      "winner": 2,
      "clean": "9/9",
      "patch_sha256": "a55093626f6dcc154b161eb567641c3bb335fc756335ff69743f3b8d5171e79c",
      "workers": [
        {
          "name": "parallax-3",
          "start": 1798597956.036239,
          "end": 1798597963.1121778,
          "sandbox_removed": true,
          "phase": "trial"
        },
        {
          "name": "parallax-2",
          "start": 1798598028.7884054,
          "end": 1798598035.9180474,
          "sandbox_removed": true,
          "phase": "trial"
        },
        {
          "name": "parallax-1",
          "start": 1798598028.5979612,
          "end": 1798598035.5748873,
          "sandbox_removed": true,
          "phase": "trial"
        },
        {
          "name": "parallax-2",
          "start": 1798598048.7922866,
          "end": 1798598049.8086414,
          "sandbox_removed": true,
          "phase": "trial"
        },
        {
          "name": "parallax-3",
          "start": 1798598049.671304,
          "end": 1798598050.7425642,
          "sandbox_removed": true,
          "phase": "trial"
        },
        {
          "name": "parallax-1",
          "start": 1798598076.5300744,
          "end": 1798598077.6502793,
          "sandbox_removed": true,
          "phase": "verification"
        }
      ]
    },
    {
      "sha": "4257f44b0ff1181dedaedee6a447e133219fcebf",
      "inference": "Controller Qwen3 0.6B Q4_K_M compact",
      "ms": 59716,
      "agents": [
        [
          {
            "method": "Model proposal",
            "result": "not executed",
            "regressions": []
          },
          {
            "method": "Python expression search \u00b7 lower bound at zero",
            "result": "9/9",
            "regressions": []
          }
        ],
        [
          {
            "method": "Model proposal",
            "result": "0/9",
            "regressions": [
              "test_parallax_contract.py::test_row_3",
              "test_parallax_contract.py::test_row_5",
              "boundary/2",
              "boundary/3"
            ]
          },
          {
            "method": "Python expression search \u00b7 minimum maximum",
            "result": "0/9",
            "regressions": [
              "test_parallax_contract.py::test_row_3",
              "test_parallax_contract.py::test_row_5",
              "boundary/2",
              "boundary/3"
            ]
          }
        ]
      ],
      "base": "4/9",
      "winner": 1,
      "clean": "9/9",
      "patch_sha256": "a55093626f6dcc154b161eb567641c3bb335fc756335ff69743f3b8d5171e79c",
      "workers": []
    }
  ],
  "extra": 625
};
