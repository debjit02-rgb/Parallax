const recording = {
  "meta": {
    "run": 52571916669,
    "sha": "31c20f04dc8dbbd3280d958e856d78f7eac5b25e",
    "repo": "debjit02-rgb/Parallax"
  },
  "connector": true,
  "ai": true,
  "fly": true,
  "base": {
    "id": "baseline",
    "expr": "0 <= age <= ttl",
    "actual": [
      true,
      true,
      true,
      false,
      false,
      true,
      true,
      true
    ],
    "passed": [
      false,
      true,
      true,
      true,
      true,
      false,
      true,
      true
    ],
    "score": 6,
    "worker": "parallax-control",
    "ms": 8059
  },
  "rows": [
    {
      "id": "exclusive",
      "expr": "0 <= age < ttl",
      "actual": [
        false,
        true,
        true,
        false,
        false,
        false,
        true,
        true
      ],
      "passed": [
        true,
        true,
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "score": 8,
      "worker": "parallax-1",
      "ms": 9520,
      "reason": "This hypothesis addresses the issue at expiry by ensuring age is strictly less than ttl, thus not allowing access exactly at ttl seconds."
    },
    {
      "id": "early",
      "expr": "0 <= age < ttl - 1",
      "actual": [
        false,
        true,
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "passed": [
        true,
        true,
        false,
        true,
        true,
        true,
        false,
        false
      ],
      "score": 5,
      "worker": "parallax-2",
      "ms": 9530,
      "reason": "This hypothesis covers the 'At expiry' failing check by allowing age to be less than ttl - 1, ensuring access is denied just before the ttl period ends."
    },
    {
      "id": "round",
      "expr": "0 <= round(age) < ttl",
      "actual": [
        false,
        true,
        true,
        false,
        false,
        false,
        false,
        true
      ],
      "passed": [
        true,
        true,
        true,
        true,
        true,
        true,
        false,
        true
      ],
      "score": 7,
      "worker": "parallax-3",
      "ms": 9522,
      "reason": "This hypothesis rounds the age, which might introduce a small risk of allowing access for a very short period after ttl, but it could be a viable workaround if ttl is an integer."
    }
  ],
  "cases": [
    [
      "At expiry",
      60,
      60,
      false
    ],
    [
      "Just issued",
      0,
      60,
      true
    ],
    [
      "Last valid second",
      59,
      60,
      true
    ],
    [
      "Already expired",
      61,
      60,
      false
    ],
    [
      "Future timestamp",
      -1,
      60,
      false
    ],
    [
      "Zero lifetime",
      0,
      0,
      false
    ],
    [
      "Fractional age",
      59.5,
      60,
      true
    ],
    [
      "Short lifetime",
      1,
      2,
      true
    ]
  ],
  "winner": "exclusive",
  "time": "29 Dec 2026 17:22 UTC"
};
