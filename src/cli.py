"""
Vizorise CLI
------------
End-to-end topic-explainer video pipeline with TTS-first timing,
Manim + Remotion rendering, objective QA, and single-scene re-roll support.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from src.audio.tts_engine import synthesize_scene_audio
from src.composer.video_composer import concat_videos, mux_video_audio
from src.config import VideoPlan, VideoStyle, get_scene_dir
from src.director.creative_director import direct_scene
from src.director.scriptwriter import write_scene_scripts
from src.knowledge.researcher import research_topic
from src.qa.scene_qa import verify_rendered_scene
from src.renderers.manim_engine import render_manim_scene
from src.renderers.remotion_bridge import render_remotion_scene

app = typer.Typer(help="Vizorise: AI-directed topic explainer video generator")
console = Console()


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug[:48] or "vizorise-video"


async def _run_pipeline(
    topic: str,
    audience: str,
    duration: int,
    quality: str,
    voice: str,
    source_file: Optional[Path],
    only_scene: Optional[str],
    force: bool,
) -> Path:
    project_id = _slugify(topic)
    output_root = Path("output") / project_id
    output_root.mkdir(parents=True, exist_ok=True)

    source_text = source_file.read_text(encoding="utf-8") if source_file and source_file.exists() else None
    console.rule(f"[bold amber]Vizorise: {topic}")

    # 1. Knowledge Engine
    kb_path = output_root / "knowledge_base.json"
    if kb_path.exists() and not force and only_scene:
        from src.config import TopicKnowledgeBase
        kb = TopicKnowledgeBase.model_validate_json(kb_path.read_text(encoding="utf-8"))
    else:
        kb = await research_topic(topic=topic, audience=audience, source_text=source_text)
        kb_path.write_text(kb.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"[green]✓[/green] Knowledge base ready ({len(kb.claims)} claims)")

    # 2. Educational Scriptwriter
    scripts_path = output_root / "scripts.json"
    if scripts_path.exists() and not force and only_scene:
        import json
        from src.config import SceneScript
        scripts = [SceneScript(**s) for s in json.loads(scripts_path.read_text(encoding="utf-8"))]
    else:
        import json
        scripts = await write_scene_scripts(kb, target_duration_sec=duration)
        scripts_path.write_text(
            json.dumps([s.model_dump() for s in scripts], indent=2),
            encoding="utf-8",
        )
    console.print(f"[green]✓[/green] Planned {len(scripts)} macro-scene(s)")

    video_style = VideoStyle()
    specs = []
    muxed_clips: list[Path] = []
    prev_archetype: Optional[str] = None
    prev_spec = None

    for script in scripts:
        scene_dir = get_scene_dir(output_root, script.scene_id)
        (scene_dir / "script.json").write_text(script.model_dump_json(indent=2), encoding="utf-8")
        muxed_path = scene_dir / "scene.mp4"
        is_target = (only_scene is None) or (only_scene == script.scene_id)

        # 3. TTS + WordTimingTrack
        audio_path, track = await synthesize_scene_audio(
            script, output_root, voice=voice, fps=30, force=(force and is_target)
        )

        # 4. Creative Director -> SceneSpec
        spec_path = scene_dir / "scene_spec.json"
        if spec_path.exists() and not force and not is_target:
            from src.config import SceneSpec
            spec = SceneSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))
        else:
            spec = await direct_scene(script, track, kb, prev_archetype=prev_archetype, prev_scene_spec=prev_spec)
            spec_path.write_text(spec.model_dump_json(indent=2), encoding="utf-8")
        prev_archetype = spec.archetype
        prev_spec = spec
        specs.append(spec)

        if is_target or not muxed_path.exists():
            console.print(
                f"  → Rendering [bold]{spec.scene_id}[/bold] via [cyan]{spec.renderer}[/cyan] "
                f"({spec.duration_frames} frames)"
            )
            if spec.renderer == "manim":
                raw_mp4 = await render_manim_scene(
                    spec, video_style, output_root, quality=quality, force=(force and is_target)
                )
            else:
                raw_mp4 = await render_remotion_scene(
                    spec, video_style, output_root, quality=quality, force=(force and is_target)
                )
            mux_video_audio(raw_mp4, audio_path, muxed_path)
            qa = verify_rendered_scene(spec, muxed_path, output_root, audio_path=audio_path)
            if not qa.passed:
                raise RuntimeError(f"QA failed for {spec.scene_id}: {qa.model_dump()}")
            console.print(f"  [green]✓[/green] {spec.scene_id} passed QA")
        else:
            console.print(f"  [dim]↺ Reusing cached {spec.scene_id}[/dim]")

        muxed_clips.append(muxed_path)

    # 5. Compose Final Video
    final_mp4 = output_root / "final.mp4"
    concat_videos(muxed_clips, final_mp4, transitions=[s.transition_out for s in specs])

    plan = VideoPlan(
        project_id=project_id,
        topic=topic,
        audience=audience,
        video_style=video_style,
        scripts=scripts,
        scenes=specs,
    )
    (output_root / "video_plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    console.print(f"\n[bold green]Done![/bold green] Final video: {final_mp4}")
    return final_mp4


@app.command()
def generate(
    topic: str = typer.Argument(..., help="Topic to explain"),
    audience: str = typer.Option("technical_curious", help="Target audience"),
    duration: int = typer.Option(55, help="Target duration in seconds"),
    quality: str = typer.Option("preview", help="Render quality: preview | balanced"),
    voice: str = typer.Option("en-US-AndrewNeural", help="Edge TTS voice"),
    source: Optional[Path] = typer.Option(None, help="Optional reference text/markdown file"),
    scene: Optional[str] = typer.Option(None, help="Re-roll only a specific scene_id"),
    force: bool = typer.Option(False, help="Force re-render ignoring cache"),
) -> None:
    """Generate a narrated, animated explainer video for any topic."""
    asyncio.run(
        _run_pipeline(
            topic=topic,
            audience=audience,
            duration=duration,
            quality=quality,
            voice=voice,
            source_file=source,
            only_scene=scene,
            force=force,
        )
    )


if __name__ == "__main__":
    app()
