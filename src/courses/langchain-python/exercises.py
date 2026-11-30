"""Runnable examples and behavioral checks for the first LangChain chapter."""

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import BaseMessage


FUNCTIONS = {
    "inspect-a-message": "inspect_reply",
    "a-small-client": "reply_text",
    "debug-the-request": "answer_question",
    "support-preview": "support_preview",
    "transcript-workshop": "build_transcript",
}


class RequestHistory(BaseCallbackHandler):
    def __init__(self):
        self.turns = []

    def on_chat_model_start(self, serialized, messages, **kwargs):
        for batch in messages:
            self.turns.append([message.content for message in batch if message.type == "human"])


class LearningCheck(Exception):
    """An actionable discrepancy between the published contract and observed output."""


def scripted_model(replies):
    history = RequestHistory()
    model = FakeListChatModel(responses=replies or ["Unused reply"], callbacks=[history])
    return model, history


def expected_result(lesson, questions, answers):
    if lesson == "inspect-a-message":
        return ("AIMessage", answers[0])
    if lesson == "transcript-workshop":
        return [dict(question=question, answer=answer) for question, answer in zip(questions, answers)]
    if lesson == "support-preview":
        if questions:
            return {"question": questions[0], "answer": answers[0]}
        return None
    return answers[0]


def exercise_cases(lesson):
    if lesson == "transcript-workshop":
        return [
            ("Questions stay in order", [" Which room? ", "", "When?"], ["Studio 8", "At noon"]),
            ("Repeated requests remain separate", ["Still open?", "Still open?"], ["Yes", "Until four"]),
            ("An empty list", [], []),
            ("Only whitespace", ["  ", "\t"], []),
        ]
    cases = [
        ("First request", "Where is the atelier?", ["Beside the courtyard."]),
        ("A different request", "When can I collect the print?", ["Thursday after noon."]),
    ]
    if lesson == "support-preview":
        cases += [
            ("Surrounding whitespace", "  Is this refundable?\n", ["Within fourteen days."]),
            ("Blank request", " \t", []),
            ("Empty request", "", []),
        ]
    return cases


def check_function(lesson, function, results=None):
    errors = []
    if results is None:
        results = []
    for label, raw_input, replies in exercise_cases(lesson):
        model, history = scripted_model(replies)
        if lesson == "transcript-workshop":
            questions = [entry.strip() for entry in raw_input if entry.strip()]
        elif lesson == "support-preview":
            questions = [raw_input.strip()] if raw_input.strip() else []
        else:
            questions = [raw_input]
        expected = expected_result(lesson, questions, replies)
        expected_text = f"{type(expected).__name__} {expected!r}"
        row = {"name": label, "input": repr(raw_input)[:280], "expected": expected_text[:280],
               "observed": "", "action": "", "passed": False}
        try:
            actual = function(model, raw_input)
        except Exception as error:
            row["observed"] = f"{type(error).__name__}: {error}"[:280]
            row["action"] = "Run this input on its own and inspect the operation that raised the exception."
            results.append(row)
            errors.append(f"{label} — input {raw_input!r}\n  {row['observed']}")
            continue
        if isinstance(actual, BaseMessage):
            row["observed"] = f"{type(actual).__name__}(content={actual.content!r})"[:280]
        else:
            row["observed"] = f"{type(actual).__name__} {actual!r}"[:280]
        if history.turns != [[question] for question in questions]:
            row["expected"] = f"Human messages: {[[q] for q in questions]!r}"[:280]
            row["observed"] = f"Human messages: {history.turns!r}"[:280]
            row["action"] = "Inspect the argument passed to invoke() and the number of model calls."
            errors.append(
                f"{label} — input {raw_input!r}\n  Expected human messages, one per call: "
                f"{questions!r}. Observed calls: {history.turns!r}. Inspect the argument to invoke()."
            )
        elif actual != expected:
            row["action"] = "Compare the type and value at the return statement with the expected result."
            errors.append(
                f"{label} — input {raw_input!r}\n  Expected {type(expected).__name__} {expected!r}. "
                f"Received {type(actual).__name__} {actual!r}."
            )
        else:
            row["passed"] = True
            print(f"PASS  {label}")
        results.append(row)
    if errors:
        raise LearningCheck("\n".join(f"RETRY  {error}" for error in errors))
    print("All behavior checks passed.")


def preview(lesson, function, live_model=None, custom_input=None):
    if custom_input is None:
        _, sample, replies = exercise_cases(lesson)[0]
    else:
        questions = custom_input["questions"]
        sample = questions if lesson == "transcript-workshop" else questions[0]
        replies = custom_input["replies"] if "replies" in custom_input else [custom_input["reply"]]
    model = live_model
    if model is None:
        model, _ = scripted_model(replies)
    print(f"Input: {sample!r}")
    print(f"Returned: {function(model, sample)!r}")
