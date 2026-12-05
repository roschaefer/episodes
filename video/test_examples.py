import subprocess

import pytest

from examples import Example, check_console, commands, docs_pages, find_example
from post import EPISODES, EpisodeError
from episode import parse
from blog import post
import recordings

SETUP = '<!--\n```scrut\n$ source "$TESTDIR/setup.sh"\n```\n-->\n\n'


def docs_page(tmp_path, text, name='example.md'):
    docs_pages.cache_clear()
    page = tmp_path / 'git-splice/docs' / name
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(text)
    return page


def test_a_console_block_is_found_in_the_docs_page_that_runs_it(tmp_path):
    docs_page(tmp_path, SETUP + 'Prose.\n\n```scrut\n$ echo "hello"\nhello\n```\n')
    example = find_example('$ echo "hello"\nhello', tmp_path)
    assert example.page == 'git-splice/docs/example.md'
    assert example.before == 'source "$TESTDIR/setup.sh"'


def test_scrut_blocks_right_after_one_another_make_one_example(tmp_path):
    docs_page(tmp_path, '```scrut\n$ echo one\none\n```\n\n```scrut\n$ echo two\ntwo\n```\n\n```scrut\n$ echo three\nthree\n```\n')
    assert find_example('$ echo one\none\n$ echo two\ntwo', tmp_path).before == ''
    assert find_example('$ echo two\ntwo\n$ echo three\nthree', tmp_path).before == 'echo one'


def test_prose_or_a_hidden_block_between_scrut_blocks_ends_an_example(tmp_path):
    docs_page(tmp_path, '```scrut\n$ echo one\none\n```\n\nProse.\n\n```scrut\n$ echo two\ntwo\n```\n'
                        '<!--\n```scrut\n$ echo hidden\n```\n-->\n```scrut\n$ echo three\nthree\n```\n')
    for body in ['$ echo one\none\n$ echo two\ntwo', '$ echo two\ntwo\n$ echo three\nthree', '$ echo hidden']:
        with pytest.raises(EpisodeError, match='no docs page runs'):
            find_example(body, tmp_path)


def test_an_example_is_prepared_by_every_command_before_it_on_its_page_hidden_or_not(tmp_path):
    docs_page(tmp_path, SETUP + '```scrut\n$ git init -q a &&\n>   cd a\n```\n\n'
                        'Then:\n\n```scrut\n$ git status --short\n```\n')
    assert find_example('$ git status --short', tmp_path).before == 'source "$TESTDIR/setup.sh"\ngit init -q a &&\n  cd a'


def test_a_changed_docs_output_stops_the_build_instead_of_showing_stale_output(tmp_path):
    docs_page(tmp_path, '```scrut\n$ echo "hello"\nhello, world\n```\n')
    with pytest.raises(EpisodeError, match='no docs page runs this console block'):
        check_console('```console\n$ echo "hello"\nhello\n```\n', tmp_path)


def test_an_untested_console_block_is_not_looked_up_and_shown_as_console(tmp_path):
    docs_page(tmp_path, '')
    assert check_console('```console untested\n$ man git\n```\n', tmp_path) == '```console\n$ man git\n```\n'


def test_an_expected_exit_code_is_tested_but_not_shown(tmp_path):
    docs_page(tmp_path, '```scrut\n$ false\n[1]\n```\n')
    find_example('$ false', tmp_path)


def test_a_block_ending_on_a_blank_line_of_output_keeps_it(tmp_path):
    docs_page(tmp_path, '```scrut\n$ git log -1 --format=%b\nbody\n\n```\n\n```scrut\n$ git log --oneline -1\nabc d\n```\n')
    find_example('$ git log -1 --format=%b\nbody\n\n$ git log --oneline -1\nabc d', tmp_path)


def test_where_several_pages_run_a_block_the_first_records_it(tmp_path):
    docs_page(tmp_path, '```scrut\n$ git splice status\n```\n', 'a.md')
    docs_page(tmp_path, '```scrut\n$ git splice status\n```\n', 'b.md')
    assert find_example('$ git splice status', tmp_path).page == 'git-splice/docs/a.md'


def test_the_recording_name_is_the_page_and_a_hash_of_what_it_shows():
    one = Example('git-splice/docs/03-concepts/02-sync-model.md', '$ git splice status', '')
    other = Example('git-splice/docs/09-scenarios/05-nested/README.md', '$ git splice status\n', '')
    assert one.name.startswith('02-sync-model-') and len(one.name) == len('02-sync-model-') + 8
    assert other.name.startswith('05-nested-')
    assert one.name.split('-')[-1] != other.name.split('-')[-1]


def test_tapes_type_commands_and_continuations_without_typing_expected_output():
    body = '$ printf "%s" \\\n>   "hello"\nhello\n$ git status\n[0]'
    assert commands(body) == ['printf "%s" \\\n  "hello"', 'git status']


def test_output_lines_starting_like_a_continuation_are_output_not_typed():
    body = '$ git splice log lib\n===  lib (main)\n< d4da194 d\n> df79a48 n\n$ git splice status'
    assert commands(body) == ['git splice log lib', 'git splice status']


@pytest.mark.parametrize('folder', ['01-git-submodules', '02-git-subtree', '17-the-rebuilt-commit-r', '18-the-sync-model'])
def test_both_languages_show_the_same_tested_examples_in_posts_and_slides(folder):
    examples = {}
    for lang in ['de', 'en']:
        source = EPISODES / folder / f'{lang}.md'
        shown = [block.beside or block for block in parse(source)]
        examples[lang] = [block.example for block in shown if block.example]
        text = post(source, 'episodes', 1, '/images', {})
        for example in examples[lang]:
            assert f'```console\n{example.body}\n```' in text
    assert examples['de'] == examples['en'] and examples['en']


def test_a_talk_attaches_a_recording_to_each_tested_console_block(tmp_path, monkeypatch):
    import talk

    plan = tmp_path / 'talk.toml'
    plan.write_text('[title]\nde = "Examples"\n[[part]]\nepisode = "01-git-submodules"\n[[part]]\nepisode = "02-git-subtree"\n')
    monkeypatch.setattr(talk, 'record_example', lambda example: tmp_path / f'{example.name}.mp4')
    blocks = talk.talk_blocks(plan, 'de')
    examples = [block for block in blocks if block.kind == 'code' and block.content.startswith('$ ') and 'man git-' not in block.content]
    assert len(examples) == 10
    assert all(block.video == tmp_path / f'{block.example.name}.mp4' for block in examples)


def recorder(tmp_path, monkeypatch):
    monkeypatch.setattr(recordings, 'EPISODES', tmp_path)
    directory = tmp_path / 'talks/recordings'
    directory.mkdir(parents=True)
    monkeypatch.setattr(recordings, 'RECORDINGS', directory)
    (directory / 'terminal.tape').write_text('Set Shell bash\nSet FontSize 38\n')
    for name in ['docs-shell.sh', 'terminal.fish']:
        (directory / name).write_text('setup')
    return directory


def test_a_changed_example_refreshes_the_recording_and_a_failed_render_keeps_the_old_video(tmp_path, monkeypatch):
    directory = recorder(tmp_path, monkeypatch)
    calls = []

    def render(args, **kwargs):
        calls.append(args)
        for pending in (tmp_path / 'media/recordings').glob('*/*.tape'):
            pending.with_suffix('.mp4').write_bytes(b'new recording')

    monkeypatch.setattr(recordings.subprocess, 'run', render)
    example = Example('git-splice/docs/page.md', '$ echo first\nfirst', 'source "$TESTDIR/setup.sh"')
    video = recordings.recording(example)
    original_mtime = (directory / f'{example.name}.tape').stat().st_mtime_ns
    recordings.recording(example)
    assert (directory / f'{example.name}.tape').stat().st_mtime_ns == original_mtime
    assert len(calls) == 1
    recordings.recording(Example(example.page, example.body, 'cd elsewhere'))
    assert len(calls) == 2
    assert (tmp_path / f'media/recordings/{example.name}/prepare.sh').read_text() == 'cd elsewhere\n'

    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args[0])

    monkeypatch.setattr(recordings.subprocess, 'run', fail)
    with pytest.raises(subprocess.CalledProcessError):
        recordings.recording(Example(example.page, '$ false', ''))
    assert video.read_bytes() == b'new recording'


def test_a_recording_prepares_hidden_in_the_docs_shell_and_types_only_the_example(tmp_path, monkeypatch):
    directory = recorder(tmp_path, monkeypatch)
    monkeypatch.setattr(recordings.subprocess, 'run', lambda *args, **kwargs: None)
    example = Example('git-splice/docs/page.md', '$ git status --short\n M app', 'git submodule add x')
    with pytest.raises(RuntimeError):
        recordings.recording(example)
    tape = (directory / f'{example.name}.tape').read_text()
    hidden, visible = tape.split('Show\n', 1)
    assert f'Type@1ms `bash talks/recordings/docs-shell.sh git-splice/docs/page.md media/recordings/{example.name}/prepare.sh`' in hidden
    assert 'Set Width 1756' in hidden and 'Set Height 696' in hidden
    assert 'Type `git status --short`' in visible
    assert 'submodule' not in tape


def test_the_type_is_the_slides_code_size_unless_the_example_needs_smaller_type():
    assert recordings.font_size('$ git status --short\n M app') == 38
    assert recordings.font_size('\n'.join(['$ git log'] + ['line'] * 9)) == 38
    assert recordings.font_size('\n'.join(['$ git log'] + ['line'] * 10)) < 38
    assert recordings.font_size('$ ' + 'x' * 72) == 36
    assert recordings.font_size('$ ' + 'x' * 200) == 38


def test_a_live_demo_types_each_line_as_a_command_in_an_empty_folder(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    content = recordings.tape('demo', '$ git clone -q x && cd x\n$ git splice status', 'live-shell.sh')
    assert 'Type@1ms `bash talks/recordings/live-shell.sh`' in content
    assert 'Type `git clone -q x && cd x`' in content
    assert 'Type `git splice status`' in content


def test_an_example_records_in_the_setup_its_page_sources(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    for script in ['git-splice/docs/readme-setup.sh', 'git-splice/docs/03-concepts/setup.bash']:
        (tmp_path / script).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / script).write_text('setup')
    example = Example('git-splice/docs/03-concepts/02-sync-model.md', '$ true',
                      'source "$TESTDIR/../readme-setup.sh" &&\n  source "$TESTDIR/setup.bash" &&\n  cd monorepo\ncheck-help document "$TESTDIR/$TESTFILE"')
    assert recordings.setup_scripts(example) == [tmp_path / 'git-splice/docs/readme-setup.sh', tmp_path / 'git-splice/docs/03-concepts/setup.bash']


def test_a_live_demo_runs_its_setup_hidden_before_the_commands_it_shows(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    content = recordings.tape('demo', '$ git status --short', 'live-shell.sh', '$ git clone -q x && cd x')
    hidden, visible = content.split('Show\n', 1)
    assert 'Type@1ms `git clone -q x && cd x`' in hidden
    assert 'clone' not in visible and 'Type `git status --short`' in visible


def test_a_recording_beside_a_diagram_has_half_the_width_and_a_name_of_its_own(tmp_path, monkeypatch):
    directory = recorder(tmp_path, monkeypatch)
    monkeypatch.setattr(recordings.subprocess, 'run', lambda *args, **kwargs: None)
    example = Example('git-splice/docs/page.md', '$ git status --short', '')
    with pytest.raises(RuntimeError):
        recordings.recording(example, beside=True)
    tape = (directory / f'{example.name}-beside.tape').read_text()
    width, _ = recordings.size()
    assert f'Set Width {recordings.size(beside=True)[0]}' in tape
    assert recordings.size(beside=True)[0] < width / 2
    assert recordings.font_size('$ ' + 'x' * 36, beside=True) < recordings.font_size('$ ' + 'x' * 36) == 38


@pytest.mark.parametrize('line', ['$ export B=$(git splice boundary lib)', 'ok   vendor/a: pushed 7d86ca5 to main'])
def test_a_line_keeps_its_last_column_free_typed_or_output(line):
    font = recordings.font_size(line, beside=True)
    width = recordings.size(beside=True)[0] - 2 * recordings.padding()
    assert recordings.terminal_columns(width, font) > len(line)


def test_a_log_line_beside_a_diagram_shrinks_the_type_below_the_full_widths_smallest_size_to_fit():
    line = '| > df79a48 (T) n  (Test <test@example.com>)'
    font = recordings.font_size(f'$ git splice log --graph lib\n{line}', beside=True)
    width = recordings.size(beside=True)[0] - 2 * recordings.padding()
    assert font < recordings.SMALLEST_FONT_SIZE
    assert recordings.terminal_columns(width, font) >= len(line)
