<!-- charter-intent-review -->
Commit: aed3d783356f3b358017313d6c06c4aad978f3bd

## Answers

### intents/event-repeats.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/event-repeats.md`: "So the next call with this event is judged again, and a failed channel loses no knock." Suppose a second call arrives while the first send is still pending and that send then fails. The second call has already received `{"message": null}`, so the knock depends on the detector sending the event again.
- `intents/event-repeats.md`: "A closed event stays closed." If a close arrives while a send is pending and the send then fails, `forget` removes the closed state, and a later open call would be judged. You could say that a failure removes only an event that is still open.
- `intents/event-repeats.md`: If an event is first not urgent and its repeat is urgent, it never gets a knock. This follows the rule in `docs/architecture.md` that a repeat starts no new judgement. However, `docs/product.md` says "A severe alert gets a knock at once" and speaks only of no "second message", so the person approving the intent should be aware of this case.
- `intents/event-repeats.md`: Check 12 says the two tests "hold no count of the scenarios", but passing with five scenarios would not catch a hard-coded count of five. It also names only one of the two tests; the other, `the two first scenarios pass`, is named in an earlier intent.
- `intents/event-repeats.md`: The new test cases named in the checks are not written yet, and `tests/store/memory.test.ts` is not in the repo at this commit, although the answers of code say each named test file is. Q3 treats these as tests for the work item to add and judges whether each check sentence covers its main case.

Highest open severity: low
