from resources_servers.format_verification.app import FormatVerificationResourcesServer as S

# verifier of the first row of data/ds3_citation_format_example.jsonl (document has 4 parts; only Part 2 is expected)
v = {"type": "string_match", "patterns": ["\\[ref:2\\]"], "expected_markers": ["[ref:2]"]}
print(S._verify_string_match("It was originally known as Roosterville [ref:2].", v))
print(S._verify_string_match("It was originally known as Roosterville [ref:1][ref:2][ref:3][ref:4].", v))
