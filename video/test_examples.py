import json
import subprocess

import pyte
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
    monkeypatch.setattr(talk, 'record_example', lambda example, **kwargs: tmp_path / f'{example.name}.mp4')
    blocks = talk.talk_blocks(plan, 'de')
    examples = [block for block in blocks if block.kind == 'code' and block.content.startswith('$ ') and 'man git-' not in block.content]
    assert len(examples) == 15
    assert all(block.video == tmp_path / f'{block.example.name}.mp4' for block in examples)


def recorder(tmp_path, monkeypatch):
    monkeypatch.setattr(recordings, 'EPISODES', tmp_path)
    directory = tmp_path / 'talks/recordings'
    directory.mkdir(parents=True)
    monkeypatch.setattr(recordings, 'RECORDINGS', directory)
    for name in ['docs-shell.sh', 'live-shell.sh', 'terminal.fish']:
        (directory / name).write_text('setup')
    return directory


HEADER = {'version': 2, 'width': 40, 'height': 10, 'font_size': 26, 'theme': {}, 'wrapped': []}


def test_a_changed_example_records_again_and_an_unchanged_one_keeps_its_cast(tmp_path, monkeypatch):
    directory = recorder(tmp_path, monkeypatch)
    calls = []

    def asciicast(command, body, beside, hidden, bold, share=None, checked=True):
        calls.append(command)
        return json.dumps(HEADER) + '\n'

    monkeypatch.setattr(recordings, 'asciicast', asciicast)
    example = Example('git-splice/docs/page.md', '$ echo first\nfirst', 'source "$TESTDIR/setup.sh"')
    cast = recordings.recording(example)
    assert cast == directory / f'{example.name}.cast'
    recordings.recording(example)
    assert len(calls) == 1
    recordings.recording(Example(example.page, example.body, 'cd elsewhere'))
    assert len(calls) == 2
    assert (tmp_path / f'media/recordings/{example.name}/prepare.sh').read_text() == 'cd elsewhere\n'
    assert calls[0] == ['bash', 'talks/recordings/docs-shell.sh', 'git-splice/docs/page.md', f'media/recordings/{example.name}/prepare.sh']


def test_a_failed_recording_keeps_the_last_cast(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    monkeypatch.setattr(recordings, 'asciicast', lambda *args, **kwargs: json.dumps(HEADER) + '\n')
    example = Example('git-splice/docs/page.md', '$ echo first', '')
    cast = recordings.recording(example)

    def fail(*args, **kwargs):
        raise TimeoutError('no prompt')

    monkeypatch.setattr(recordings, 'asciicast', fail)
    with pytest.raises(TimeoutError):
        recordings.recording(Example(example.page, '$ echo first', 'cd elsewhere'))
    assert json.loads(cast.read_text()) == HEADER


def test_a_line_too_wide_for_the_slide_is_reported_on_every_build(tmp_path, monkeypatch, capsys):
    recorder(tmp_path, monkeypatch)
    monkeypatch.setattr(recordings, 'asciicast', lambda *args, **kwargs: json.dumps({**HEADER, 'wrapped': ['a line too wide']}) + '\n')
    example = Example('git-splice/docs/page.md', '$ echo first', '')
    recordings.recording(example)
    recordings.recording(example)
    assert capsys.readouterr().err.count('a line too wide') == 2


def test_an_example_records_in_the_setup_its_page_sources(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    for script in ['git-splice/docs/readme-setup.sh', 'git-splice/docs/03-concepts/setup.bash']:
        (tmp_path / script).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / script).write_text('setup')
    example = Example('git-splice/docs/03-concepts/02-sync-model.md', '$ true',
                      'source "$TESTDIR/../readme-setup.sh" &&\n  source "$TESTDIR/setup.bash" &&\n  cd monorepo\ncheck-help document "$TESTDIR/$TESTFILE"')
    assert recordings.setup_scripts(example) == [tmp_path / 'git-splice/docs/readme-setup.sh', tmp_path / 'git-splice/docs/03-concepts/setup.bash']


def test_every_recording_has_the_same_type_beside_a_diagram_fewer_columns_and_a_name_of_its_own(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    casts = []
    monkeypatch.setattr(recordings, 'asciicast', lambda command, body, beside, hidden, bold, share=None, checked=True: casts.append(beside) or json.dumps(HEADER) + '\n')
    example = Example('git-splice/docs/page.md', '$ git status --short', '')
    assert recordings.recording(example, beside=True).name == f'{example.name}-beside.cast'
    assert casts == [True]
    full, beside = recordings.geometry(), recordings.geometry(beside=True)
    assert beside[0] < full[0] and beside[1] == full[1]


def screen(*lines, columns=80):
    shown = recordings.Screen(columns, 10)
    pyte.Stream(shown).feed('\r\n'.join(lines))
    return shown


def test_a_line_too_wide_wraps_between_words_and_is_named():
    lines, cursor, wrapped = recordings.view(screen('$ git splice pull', '!!   vendor/a: conflict -- resolve it'), 20, 10)
    assert [''.join(char.data for char in line) for line in lines] == ['$ git splice pull', '!!   vendor/a: ', 'conflict -- resolve ', 'it']
    assert wrapped == ['!!   vendor/a: conflict -- resolve it']
    assert cursor == (3, 2)


def test_a_word_wider_than_a_line_breaks_where_the_line_is_full():
    lines, _, _ = recordings.view(screen('a' * 25), 10, 10)
    assert [len(line) for line in lines] == [10, 10, 5]


def test_more_lines_than_rows_show_the_last_ones():
    lines, cursor, _ = recordings.view(screen(*(f'line {n}' for n in range(8))), 20, 3)
    assert [''.join(char.data for char in line) for line in lines] == ['line 5', 'line 6', 'line 7']
    assert cursor == (2, 6)


def test_a_frame_keeps_the_colors_and_the_cursor(tmp_path):
    shown = screen('\x1b[34mgit\x1b[m status')
    drawn = recordings.frame(*recordings.view(shown, 20, 5)[:2], False)
    replayed = screen(drawn)
    assert replayed.display[0].rstrip() == 'git status'
    assert replayed.buffer[0][0].fg == 'blue' and replayed.buffer[0][4].fg == 'default'
    assert (replayed.cursor.y, replayed.cursor.x) == (0, 10)


def test_a_recording_types_the_commands_after_the_hidden_ones_and_keeps_what_they_print(monkeypatch):
    monkeypatch.setattr(recordings, 'TYPING', 0)
    monkeypatch.setattr(recordings, 'PAUSES', {'start': 0, 'command': 0, 'end': 0.1})
    shell = ['env', 'PS1=$ ', 'HISTFILE=/dev/null', 'bash', '--norc', '--noprofile', '-i']
    cast = recordings.asciicast(shell, '$ echo "$GREETING"\nhello', hidden='$ export GREETING=hello')
    header, *events = (json.loads(line) for line in cast.splitlines())
    assert (header['width'], header['font_size']) == (recordings.geometry()[0], 26)
    replayed = recordings.Screen(header['width'], header['height'])
    for _, _, data in events:
        pyte.Stream(replayed).feed(data)
    assert [line.rstrip() for line in replayed.display if line.strip()] == ['$ echo "$GREETING"', 'hello', '$']
    assert 'GREETING=hello' not in ''.join(data for _, _, data in events)


FISH = ['fish', '--private', '--no-config', '--init-command', f'source {EPISODES / "talks" / "recordings" / "terminal.fish"}']


@pytest.fixture
def terminal(tmp_path, monkeypatch):
    """A recording's terminal at full speed, in an empty folder outside any Git repository."""
    monkeypatch.setattr(recordings, 'TYPING', 0)
    monkeypatch.setattr(recordings, 'PAUSES', {'start': 0, 'command': 0, 'end': 0.1})
    monkeypatch.setenv('GIT_CEILING_DIRECTORIES', str(tmp_path.parent))
    return FISH[:-1] + [f'cd {tmp_path}; {FISH[-1]}']


def replay(cast):
    header, *events = (json.loads(line) for line in cast.splitlines())
    shown = recordings.Screen(header['width'], header['height'])
    for _, _, data in events:
        pyte.Stream(shown).feed(data)
    return shown


def bold_text(shown):
    return [''.join(char.data for char in shown.buffer[y].values() if char.bold).strip() for y in range(shown.lines)]


def test_only_the_command_a_slide_is_about_shows_in_bold(terminal):
    shown = replay(recordings.asciicast(terminal, '$ echo set up\nset up\n$ echo the point\nthe point', bold=(1,)))
    lines = [line.rstrip() for line in shown.display if line.strip()]
    assert lines == ['$ echo set up', 'set up', '$ echo the point', 'the point', '$']
    assert [text for text in bold_text(shown) if text] == ['echo the point']


def test_fishs_keyboard_modes_bold_nothing(terminal):
    shown = replay(recordings.asciicast(terminal, '$ echo one\none\n$ echo two\ntwo'))
    assert not any(bold_text(shown))


def test_a_recordings_prompt_names_a_linked_worktree_and_nothing_in_the_main_one(terminal, monkeypatch):
    for variable in ('AUTHOR', 'COMMITTER'):
        monkeypatch.setenv(f'GIT_{variable}_NAME', 'Test')
        monkeypatch.setenv(f'GIT_{variable}_EMAIL', 'test@example.com')
    body = '$ git init -q main && cd main && git commit -q --allow-empty -m a\n$ git worktree add -q ../edited\n$ cd ../edited\n$ cd ../main'
    lines = [line.rstrip() for line in replay(recordings.asciicast(terminal, body)).display if line.strip()]
    assert lines == ['$ git init -q main && cd main && git commit -q --allow-empty -m a',
                     '$ git worktree add -q ../edited', '$ cd ../edited', '[edited] $ cd ../main', '$']


def test_a_recording_whose_output_differs_from_the_docs_fails_instead_of_showing_the_difference(terminal):
    with pytest.raises(EpisodeError, match="echo one"):
        recordings.asciicast(terminal, '$ echo one\ntwo')
    with pytest.raises(EpisodeError, match="not-a-command"):
        recordings.asciicast(terminal, '$ not-a-command')


def test_a_recording_shows_what_the_docs_expect_with_blank_lines_tabs_globs_and_exit_codes(terminal):
    recordings.asciicast(terminal, "$ printf 'a\\tb\\n\\nc\\n'\na\tb\n\nc\n$ echo abc\na* (glob)\n$ false\n[1]\n$ echo \\\n>   continued\ncontinued")


def test_a_recording_runs_a_variable_set_as_in_bash_and_shows_it_as_typed(terminal):
    shown = replay(recordings.asciicast(terminal, '$ B=$(echo one)\n$ echo "$B"\none'))
    lines = [line.rstrip() for line in shown.display if line.strip()]
    assert lines == ['$ B=$(echo one)', '$ echo "$B"', 'one', '$']


def test_a_live_demos_output_is_not_checked_against_any_docs(terminal):
    recordings.asciicast(terminal, '$ echo whatever it prints', checked=False)


def test_a_recording_is_recorded_again_when_its_section_names_another_command(tmp_path, monkeypatch):
    recorder(tmp_path, monkeypatch)
    bolds = []
    monkeypatch.setattr(recordings, 'asciicast', lambda command, body, beside, hidden, bold, share=None, checked=True: bolds.append(bold) or json.dumps(HEADER) + '\n')
    example = Example('git-splice/docs/page.md', '$ git splice pull a\n$ git splice status', '')
    recordings.recording(example, section='git splice pull')
    recordings.recording(example, section='Something else')
    assert bolds == [(0,), (1,)]
