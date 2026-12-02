from pathlib import Path

import pytest

from examples import commands, example, expand_examples
from post import EPISODES, EpisodeError
from episode import parse
from blog import post
import recordings


def fixture_example(tmp_path, body='$ echo "hello"\nhello'):
    source = tmp_path / 'git-splice/docs/example.md'
    source.parent.mkdir(parents=True)
    source.write_text(f'<!-- example: demo -->\n```scrut\n{body}\n```\n<!-- /example -->\n')
    (tmp_path / 'examples.toml').write_text('[demo]\nsource = "git-splice/docs/example.md"\n')
    return source


def test_blog_and_video_expansion_share_tested_output_but_only_video_keeps_the_id(tmp_path):
    fixture_example(tmp_path)
    reference = '<!-- example: demo -->'
    assert expand_examples(reference, root=tmp_path) == '```console\n$ echo "hello"\nhello\n```'
    assert expand_examples(reference, root=tmp_path, metadata=True).startswith('```console example=demo\n')


def test_missing_or_duplicated_regions_fail_instead_of_silently_using_stale_code(tmp_path):
    source = fixture_example(tmp_path)
    source.write_text(source.read_text() * 2)
    with pytest.raises(EpisodeError, match='exactly one'):
        example('demo', tmp_path)
    source.write_text('The example was removed.\n')
    with pytest.raises(EpisodeError, match='exactly one'):
        example('demo', tmp_path)


def test_unknown_examples_report_the_name(tmp_path):
    fixture_example(tmp_path)
    with pytest.raises(EpisodeError, match='unknown example: typo'):
        example('typo', tmp_path)


def test_tapes_type_commands_and_continuations_without_typing_expected_output():
    body = '$ printf "%s" \\\n>   "hello"\nhello\n$ git status\n[0]'
    assert commands(body) == ['printf "%s" \\\n  "hello"', 'git status']


def test_output_lines_starting_like_a_continuation_are_output_not_typed():
    body = '$ git splice log lib\n===  lib (main)\n< d4da194 d\n> df79a48 n\n$ git splice status'
    assert commands(body) == ['git splice log lib', 'git splice status']


@pytest.mark.parametrize('name,folder', [('subtree-add', '02-git-subtree'), ('subtree-history', '02-git-subtree'), ('subtree-squash', '02-git-subtree'), ('subtree-rejoin', '02-git-subtree'), ('submodule-add', '01-git-submodules'), ('submodule-gitlink', '01-git-submodules'), ('submodule-log', '01-git-submodules'), ('submodule-clone', '01-git-submodules'), ('submodule-worktree-shared', '01-git-submodules'), ('submodule-status', '01-git-submodules'), ('rebuild-log', '17-the-rebuilt-commit-r'), ('push-edit-worktree', '17-the-rebuilt-commit-r'), ('push-rebuilt-commit', '17-the-rebuilt-commit-r'), ('push-bump', '17-the-rebuilt-commit-r'), ('sync-status', '18-the-sync-model'), ('sync-pull', '18-the-sync-model'), ('sync-pull-log', '18-the-sync-model'), ('sync-push-bump', '18-the-sync-model')])
@pytest.mark.parametrize('lang', ['de', 'en'])
def test_both_languages_use_the_same_documentation_example_in_posts_and_slides(name, folder, lang):
    source = EPISODES / folder / f'{lang}.md'
    block, = [block for block in parse(source) if block.example == name]
    assert block.content == example(name)
    text = post(source, 'episodes', 1, '/images', {})
    assert f'```console\n{example(name)}\n```' in text
    assert '<!-- example:' not in text


def test_a_changed_example_refreshes_the_recording_and_a_failed_render_keeps_the_old_video(tmp_path, monkeypatch):
    import subprocess

    monkeypatch.setattr(recordings, 'EPISODES', tmp_path)
    directory = tmp_path / 'talks/recordings'
    directory.mkdir(parents=True)
    monkeypatch.setattr(recordings, 'RECORDINGS', directory)
    (directory / 'terminal.tape').write_text('Set Shell bash\n')
    for name in ['docs-shell.sh', 'terminal.fish']:
        (directory / name).write_text('setup')
    setup = tmp_path / 'git-splice/docs/05-comparisons/scrut-setup.sh'
    setup.parent.mkdir(parents=True)
    setup.write_text('setup')
    page = setup.parent / '01-git/page.md'
    page.parent.mkdir()
    page.write_text('```scrut\n$ source "$TESTDIR/../scrut-setup.sh"\n```\n')
    body = ['$ echo first\nfirst']
    monkeypatch.setattr(recordings, 'example', lambda name: body[0])
    monkeypatch.setattr(recordings, 'example_config', lambda name: {'source': 'git-splice/docs/05-comparisons/01-git/page.md'})
    calls = []

    def render(args, **kwargs):
        calls.append(args)
        (tmp_path / 'media/recordings/demo/demo.mp4').write_bytes(b'new recording')

    monkeypatch.setattr(recordings.subprocess, 'run', render)
    video = recordings.recording('demo')
    original_mtime = (directory / 'demo.tape').stat().st_mtime_ns
    recordings.recording('demo')
    assert (directory / 'demo.tape').stat().st_mtime_ns == original_mtime
    assert len(calls) == 1
    body[0] = '$ echo changed\nchanged'
    recordings.recording('demo')
    assert len(calls) == 2
    assert 'Type `echo changed`' in (directory / 'demo.tape').read_text()
    body[0] = '$ false\n[1]'

    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args[0])

    monkeypatch.setattr(recordings.subprocess, 'run', fail)
    with pytest.raises(subprocess.CalledProcessError):
        recordings.recording('demo')
    assert video.read_bytes() == b'new recording'


def test_multiple_scrut_cases_become_one_visible_example(tmp_path):
    source = fixture_example(tmp_path)
    source.write_text(source.read_text().replace('hello\n```', 'hello\n```\n\n```scrut\n$ echo next\nnext\n```'))
    assert example('demo', tmp_path) == '$ echo "hello"\nhello\n$ echo next\nnext'


def test_an_expected_exit_code_is_tested_but_not_shown(tmp_path):
    source = fixture_example(tmp_path)
    source.write_text(source.read_text().replace('hello\n```', 'hello\n[1]\n```'))
    assert example('demo', tmp_path) == '$ echo "hello"\nhello'


def test_a_region_with_prose_is_rejected_instead_of_typing_it_as_code(tmp_path):
    source = fixture_example(tmp_path)
    source.write_text(source.read_text().replace('<!-- /example -->', 'Some prose.\n<!-- /example -->'))
    with pytest.raises(EpisodeError, match='only scrut blocks'):
        example('demo', tmp_path)


def test_a_talk_automatically_attaches_the_recordings_to_the_named_examples(tmp_path, monkeypatch):
    import talk

    plan = tmp_path / 'talk.toml'
    plan.write_text('[title]\nde = "Examples"\n[[part]]\nepisode = "01-git-submodules"\n[[part]]\nepisode = "02-git-subtree"\n')
    names = []

    def recorded(name):
        names.append(name)
        return tmp_path / f'{name}.mp4'

    monkeypatch.setattr(talk, 'record_example', recorded)
    blocks = talk.talk_blocks(plan, 'de')
    assert names == ['submodule-add', 'submodule-gitlink', 'submodule-status', 'submodule-clone', 'submodule-log', 'submodule-worktree-shared', 'subtree-add', 'subtree-history', 'subtree-squash', 'subtree-rejoin']
    assert [block.video.name for block in blocks if block.video] == ['submodule-add.mp4', 'submodule-gitlink.mp4', 'submodule-status.mp4', 'submodule-clone.mp4', 'submodule-log.mp4', 'submodule-worktree-shared.mp4', 'subtree-add.mp4', 'subtree-history.mp4', 'subtree-squash.mp4', 'subtree-rejoin.mp4']


def test_the_status_recording_prepares_the_submodule_hidden_and_fills_the_content_area_with_code_sized_type():
    content = recordings.tape('submodule-status')
    hidden, visible = content.split('Show\n', 1)
    assert 'Set FontSize 38' in hidden
    assert 'Set Width 1756' in hidden and 'Set Height 696' in hidden
    assert 'Type@1ms `git submodule add' in hidden
    assert 'Type@1ms `git commit' in hidden
    assert 'Type `echo "fix" >>vendor/lib/src/parse.txt`' in visible
    assert 'Type `git status --short`' in visible
    assert 'git submodule add' not in visible


def test_a_live_demo_types_each_line_as_a_command_in_an_empty_folder(tmp_path, monkeypatch):
    directory = tmp_path / 'talks/recordings'
    directory.mkdir(parents=True)
    monkeypatch.setattr(recordings, 'RECORDINGS', directory)
    (directory / 'terminal.tape').write_text('Set Shell bash\n')
    content = recordings.tape('demo', '$ git clone -q x && cd x\n$ git splice status', 'live-shell.sh', {})
    assert 'Type@1ms `bash talks/recordings/live-shell.sh`' in content
    assert 'Type `git clone -q x && cd x`' in content
    assert 'Type `git splice status`' in content


def test_an_example_records_in_the_setup_its_docs_page_sources(tmp_path, monkeypatch):
    monkeypatch.setattr(recordings, 'EPISODES', tmp_path)
    page = tmp_path / 'git-splice/docs/03-concepts/02-sync-model.md'
    page.parent.mkdir(parents=True)
    page.write_text('<!--\n```scrut\n$ source "$TESTDIR/../readme-setup.sh" &&\n>   source "$TESTDIR/setup.bash" &&\n>   cd monorepo\n```\n-->\n\n```scrut\n$ git splice status\n```\n')
    for script in ['git-splice/docs/readme-setup.sh', 'git-splice/docs/03-concepts/setup.bash']:
        (tmp_path / script).write_text('setup')
    monkeypatch.setattr(recordings, 'example_config', lambda name: {'source': 'git-splice/docs/03-concepts/02-sync-model.md'})
    assert recordings.setup('demo') == 'source "$TESTDIR/../readme-setup.sh" &&\n  source "$TESTDIR/setup.bash" &&\n  cd monorepo'
    assert recordings.setup_scripts('demo') == [tmp_path / 'git-splice/docs/readme-setup.sh', tmp_path / 'git-splice/docs/03-concepts/setup.bash']
    assert 'Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/03-concepts/02-sync-model.md`' in recordings.tape('demo', '$ true', None, {})
