import pytest

from tests.support.pipes import SynthesizedPipe, render_pipe_detail

pytestmark = pytest.mark.unit

_PIPE = SynthesizedPipe(
    filter_patterns=({"eventName": ["INSERT"]},),
    input_template='{"personId": "<$.dynamodb.NewImage.personId.S>", "identityId": "<$.dynamodb.NewImage.identityId.S>"}',
    source="modulith-core.person",
    detail_type="person.created",
)
_INSERT = {
    "eventName": "INSERT",
    "dynamodb": {"NewImage": {"personId": {"S": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"}, "identityId": {"S": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V"}}},
}


def test_render_pipe_detail_fills_the_template_from_the_record() -> None:
    detail = render_pipe_detail(_PIPE, _INSERT)

    assert detail == {"personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G", "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V"}


def test_render_pipe_detail_skips_a_record_the_filter_drops() -> None:
    assert render_pipe_detail(_PIPE, {"eventName": "REMOVE", "dynamodb": {}}) is None


def test_render_pipe_detail_refuses_an_unsupported_filter_pattern() -> None:
    pipe = SynthesizedPipe(
        filter_patterns=({"dynamodb": {"Keys": {"personId": {"S": [{"prefix": "01"}]}}}},), input_template="{}", source="", detail_type=""
    )

    with pytest.raises(ValueError, match=r"^unsupported filter pattern"):
        render_pipe_detail(pipe, _INSERT)


def test_render_pipe_detail_refuses_a_path_missing_from_the_record() -> None:
    record = {"eventName": "INSERT", "dynamodb": {"NewImage": {"personId": {"S": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"}}}}

    with pytest.raises(ValueError, match=r"^<\$\.dynamodb\.NewImage\.identityId\.S> is not in the record$"):
        render_pipe_detail(_PIPE, record)


def test_render_pipe_detail_refuses_an_unsupported_template_token() -> None:
    pipe = SynthesizedPipe(
        filter_patterns=({"eventName": ["INSERT"]},), input_template='{"at": "<aws.pipes.event.ingestion-time>"}', source="", detail_type=""
    )

    with pytest.raises(ValueError, match=r"^unsupported template token <aws\.pipes\.event\.ingestion-time>$"):
        render_pipe_detail(pipe, _INSERT)
