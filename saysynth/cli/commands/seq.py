"""
Play a sequence of `chord`, `midi`, `note`, and/or `arp` tracks via yaml configuration.
"""

import copy
import json
import multiprocessing
import os
import time
from argparse import ArgumentError
from multiprocessing.pool import ThreadPool as Pool
from typing import Dict

import click
import yaml

from saysynth.cli.colors import blue, green, red, yellow
from saysynth.cli.commands import arp, chord, midi, note
from saysynth.cli.options import (
    expand_opt_name,
    seq_command_arg,
    seq_opts,
    set_config_overrides_opt,
)
from saysynth.core import controller
from saysynth.core.play import play_files
from saysynth.lib import remote
from saysynth.utils import calculate_total_duration


def run_remote(**kwargs):
    """
    Execute sequence rendering on a remote server and play back locally.
    """
    # Extract remote configuration
    remote_server = kwargs.pop("remote_server", "")
    remote_workspace = kwargs.pop("remote_workspace", "")
    remote_command_prefix = kwargs.pop("remote_command_prefix", "uv run")
    keep_temp = kwargs.pop("keep_temp", False)
    effects = kwargs.pop("effects", None)
    vst_path = kwargs.pop("vst_path", None)
    command = kwargs.get("command")
    config_path = kwargs.get("base_config")

    if not remote_server:
        raise click.ClickException(
            "Remote server not specified. Set SAYSYNTH_REMOTE_SERVER environment variable "
            "or use --remote-server option."
        )

    if not remote_workspace:
        raise click.ClickException(
            "Remote workspace not specified. Set SAYSYNTH_REMOTE_WORKSPACE environment variable "
            "or use --remote-workspace option."
        )

    if not config_path:
        raise click.ClickException("Config file required for remote execution")

    # Create local temp directory for downloaded files
    local_temp_dir = remote.create_temp_dir()

    # Generate unique remote temp directory name
    remote_temp_name = f"saysynth_remote_{int(time.time())}"
    remote_temp_dir = f"/tmp/{remote_temp_name}"

    # Get control path and setup SSH connection
    control_path = remote.get_control_path(remote_server)

    try:
        # Setup SSH ControlMaster
        remote.setup_ssh_control(remote_server, control_path)

        # Create remote temp directory
        returncode, stdout, stderr = remote.execute_remote(
            f"mkdir -p {remote_temp_dir}", remote_server, control_path
        )

        if returncode != 0:
            raise remote.RemoteExecutionError(
                f"Failed to create remote temp directory: {stderr}"
            )

        # Upload config file to remote
        config_filename = os.path.basename(config_path.name)
        remote_config_path = f"{remote_temp_dir}/{config_filename}"
        remote.upload_file(
            config_path.name, remote_config_path, remote_server, control_path
        )

        # Build remote command - always use "render" for remote execution
        # even if command is "play" or "start", since we'll play locally
        render_command = "render" if command in ["play", "start", "render"] else command
        remote_command = (
            f"{remote_command_prefix} sy seq {render_command} {remote_config_path}"
        )
        remote_command += f" --output-dir {remote_temp_dir}"

        # Add any track/device filters
        tracks = kwargs.get("tracks")
        if tracks:
            for track in tracks:
                remote_command += f" --tracks {track}"

        audio_devices = kwargs.get("audio_devices")
        if audio_devices:
            for ad in audio_devices:
                remote_command += f" --audio-devices {ad}"

        # Execute remote render
        click.echo(f"🖥️  {green('rendering')} on {blue(remote_server)}...", err=True)
        returncode, stdout, stderr = remote.execute_remote(
            remote_command, remote_server, control_path, cwd=remote_workspace
        )

        if returncode != 0:
            click.echo(f"❌ {red('Remote render failed')}:", err=True)
            click.echo(stderr, err=True)
            raise remote.RemoteExecutionError(
                f"Remote render failed with code {returncode}"
            )

        # Show remote output
        if stdout:
            click.echo(stdout, err=False)

        # Download rendered files
        downloaded_files = remote.download_files(
            remote_temp_dir, local_temp_dir, remote_server, control_path
        )

        if not downloaded_files:
            raise remote.RemoteExecutionError("No files were rendered remotely")

        # Filter for audio files only (skip text files)
        audio_files = [
            f for f in downloaded_files if f.endswith((".aiff", ".wav", ".aif"))
        ]

        if not audio_files:
            click.echo(
                f"⚠️  {yellow('No audio files to play')} (use render-text for text output)",
                err=True,
            )
            return

        # Play the downloaded files locally using Player
        click.echo(f"🎵 {green('playing')} locally...", err=True)

        # Load config to get sequence name
        with open(config_path.name, "r") as f:
            config = yaml.safe_load(f)
            seq_name = config.get("name", "remote-seq")

        # Parse effects configuration
        effects_config = None
        if effects:
            try:
                effects_config = json.loads(effects)
                if not isinstance(effects_config, list):
                    effects_config = [effects_config]
            except json.JSONDecodeError:
                try:
                    effects_config = yaml.safe_load(effects)
                    if not isinstance(effects_config, list):
                        effects_config = [effects_config]
                except yaml.YAMLError as e:
                    click.echo(
                        f"⚠️  {yellow('Warning')}: Failed to parse effects config: {e}",
                        err=True,
                    )

        play_files(
            file_paths=audio_files,
            seq_name=seq_name,
            track_name="remote",
            keep_temp=keep_temp,
            wait=False,
            temp_dirs=[local_temp_dir],
            effects_config=effects_config,
            vst_paths=list(vst_path) if vst_path else None,
        )

    finally:
        # Cleanup remote files
        remote.cleanup_remote_files(remote_temp_dir, remote_server, control_path)

        # Cleanup SSH connection
        remote.cleanup_ssh_control(control_path, remote_server)


def run(**kwargs):
    # Check if this is a remote execution request
    is_remote = kwargs.pop("remote", False)

    if is_remote:
        # Handle remote execution
        return run_remote(**kwargs)

    controller.ensure_pid_log()

    # process configurations
    config_path = kwargs.pop("base_config")
    command = kwargs.pop("command")
    output_dir = kwargs.pop("output_dir", "./")

    # Remove remote-related kwargs that we don't need for local execution
    kwargs.pop("remote_server", None)
    kwargs.pop("remote_workspace", None)
    kwargs.pop("remote_command_prefix", None)
    kwargs.pop("keep_temp", None)

    if config_path:
        # print config
        if command == "echo":
            click.echo(str(config_path.read()))
            return
        base_config = yaml.safe_load(config_path)
    else:
        base_config = {"name": "*"}

    globals = base_config.pop("globals", {})
    seq = base_config.pop("name", None)
    if seq is None:
        raise ArgumentError("You must set a `name` in your sequence config")

    tracks = kwargs.get("tracks", None) or []
    audio_devices = kwargs.get("audio_devices", None) or []

    # log sequence name
    click.echo("-" * 79, err=True)
    click.echo(f"{red('sequence')}: {yellow(seq)}", err=True)
    click.echo("-" * 79, err=True)

    # play/start sequences/tracks
    if command in ["play", "start", "render", "render-text"]:
        track_configs = []
        for track, base_track_config in base_config.get("tracks", {}).items():
            # optionally skip tracks
            if len(tracks) and track not in tracks:
                continue

            # allow for track-specific overrides
            config_overrides = kwargs.get("config_overrides", {})
            track_overrides = config_overrides.pop(track, {})
            config_overrides.update(track_overrides)

            # create track config
            track_options = copy.copy(globals)  # start with globals
            base_track_options = {
                expand_opt_name(k): v
                for k, v in base_track_config.get("options", {}).items()
            }  # expand the names of shortened sequence options
            track_options.update(base_track_options)
            track_options.update(config_overrides)

            # optionally filter by audio device
            ad = track_options.get("audio_device", None)
            if len(audio_devices) and ad not in audio_devices:
                continue

            # optionally start tracks immediately
            if command == "start":
                track_options["start_count"] = 0

            # optionally render tracks
            if command in ["render", "render-text"]:
                try:
                    os.makedirs(output_dir)
                except FileExistsError:
                    pass
                base_file = f"{seq}-{track}-{base_track_config['type']}"

                if command == "render":
                    track_options["audio_output_file"] = os.path.join(
                        output_dir,
                        f"{base_file}.aiff",
                    )
                elif command == "render-text":
                    track_options["output_file"] = os.path.join(
                        output_dir,
                        f"{base_file}.txt",
                    )
            # construct track configs
            base_track_config["options"] = track_options
            track_configs.append((seq, track, ad, base_track_config, command))

        # run everything with intelligent concurrency limiting
        # Limit to CPU count or number of tracks, whichever is smaller
        cpu_count = multiprocessing.cpu_count()
        # Use at most 75% of CPUs to leave room for system processes
        max_workers = max(1, int(cpu_count * 0.75))
        num_workers = min(max_workers, len(track_configs))

        click.echo(
            f"🔄 {green('processing')} {blue(len(track_configs))} tracks with {blue(num_workers)} workers",
            err=True,
        )

        # Initialize NLTK resources before forking to avoid issues with LazyCorpusLoader
        from saysynth.lib import nlp

        nlp.word_to_syllable_count("test")  # Forces CMU dict to load

        for _ in Pool(num_workers).imap(run_track_func, track_configs):
            continue

    if command == "stop":
        if len(audio_devices):
            for ad in audio_devices:
                click.echo(
                    f"🛑 {red('stopping')} ➡️ all tracks on  {yellow('audio_device')}: {blue(ad)}",
                    err=True,
                )
                controller.stop_child_pids(seq, track=None, ad=ad)

        else:
            if not len(tracks):
                tracks = ["*"]
            for track in tracks:
                click.echo(
                    f"🛑 {red('stopping')} ➡️ {yellow('track')}: {blue(track)}",
                    err=True,
                )
                controller.stop_child_pids(seq, track)


TRACK_FUNCS: Dict[str, callable] = {
    "chord": chord.run,
    "midi": midi.run,
    "note": note.run,
    "arp": arp.run,
}


def run_track_func(item):
    seq_name, track, ad, kwargs, command = item
    pid = os.getpid()
    parent_pid_file = controller.add_parent_pid(seq_name, track, ad, pid)
    type = kwargs.get("type", None)
    options = kwargs.get("options", {})
    options["parent_pid"] = pid  # pass parent id to child process.
    options["parent_pid_file"] = parent_pid_file

    if type not in TRACK_FUNCS:
        raise ValueError(
            f"Invalid track type: {type}. Choose from: {','.join(TRACK_FUNCS.keys())}"
        )
    colorfx = green
    if command == "stop":
        colorfx = red

    # calculate total_duration of track
    total_duration = calculate_total_duration(**options)

    click.echo(
        f"▶️ {colorfx(f'{command}ing')} ➡️ {yellow('track')}: {blue(track).ljust(25)} {yellow('audio_device')}: {blue(ad or 'default').ljust(20)} {yellow('parent_pid')}: {blue(pid).ljust(15)} {yellow('total_duration')}: {blue(total_duration)}",
        err=True,
    )
    return TRACK_FUNCS.get(type)(**options)


@click.command(
    context_settings=dict(
        ignore_unknown_options=True,
        allow_extra_args=True,
    )
)
@seq_command_arg
@click.argument("base_config", type=click.File(), required=False)
@seq_opts
@click.pass_context
def cli(context, **kwargs):
    """
    Play a sequence of `chord`, `midi`, `note`, and/or `arp` tracks
    via yaml configuration.

    BASE_CONFIG is a path to a yaml file.

    COMMAND can be:

        play: Plays the sequence as specified in the config file

        start Starts all tracks in the sequence, irregardless of their "start" times.

        stop: Stop tracks in the sequence.

        render: Writes out individual aiff/wav files for each track in the sequence.

        render-text: Writes out say DSL files as text for each track in the sequence.

        echo: Pretty print the sequence config to the console.

    """
    run(**set_config_overrides_opt(context, **kwargs))
