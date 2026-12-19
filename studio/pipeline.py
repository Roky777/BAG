"""Execute the selected production tools as workflow stages."""
from pathlib import Path, PurePosixPath
import json
import hashlib

from .runner import StageError, StudioError
from .tools import record, capabilities


def game_fingerprint(game):
    """Fingerprint game inputs, excluding generated caches and inspection metadata."""
    from .runner import read_digest
    from .web import game_files
    parts = [(relative.as_posix(), read_digest(path)) for path,relative in game_files(game)]
    return hashlib.sha256(json.dumps(sorted(parts)).encode()).hexdigest()


def selected_plan(source):
    from .production import load_spec, require, ident
    spec = load_spec(source,"production/pipeline.json")
    require(type(spec.get("version")) is int and spec["version"] in {1, 2},
            "Production pipeline version must be 1 or 2.")
    from .blocking import blocking_path
    blocking_path(spec)
    require(spec.get("animation_quality", "legacy") in {"production", "professional", "legacy"},
            "Choose the animation quality workflow.")
    for key in ("art_direction","reference_qualities","target_devices"):
        require(isinstance(spec.get(key),str) and bool(spec[key].strip()),"Describe "+key+" in the production plan.")
    budget=spec.get("budgets")
    require(isinstance(budget,dict) and all(type(budget.get(key)) is int and budget[key]>0 for key in ("max_package_bytes","max_ready_ms")),
            "Agree positive package size and local ready-time budgets.")
    design = spec.get("design")
    require(isinstance(design,dict) and design.get("kind") in {"character","environment"},"Select a character or environment design review.")
    require(isinstance(design.get("source"),str) and bool(design["source"].strip()),"Name the design source file.")
    motion=spec.get("animation")
    require(isinstance(motion,dict) and motion.get("method") in {"rigby","native_rig","blender","spine","drawn","custom"},"Select an animation method.")
    require(design["kind"]!="character" or motion["method"] in {"rigby","native_rig","blender","spine"},"Character animation requires an editable skeletal rig; use Rigby2D, Blender, Spine or the native rig. Pose sheets are visual reference only.")
    require(isinstance(motion.get("reason"),str) and bool(motion["reason"].strip()),"Explain why the animation method fits the game.")
    require(isinstance(motion.get("source"),str) and bool(motion["source"].strip()),"Name the planned animation source file.")
    if motion["method"] in {"rigby","native_rig","blender","spine"}:
        target=motion.get("integration")
        require(isinstance(target,str) and bool(target.strip()),"Name the packaged game integration directory for the exported character.")
        path=PurePosixPath(target)
        require(not path.is_absolute() and ".." not in path.parts and "\\" not in target,"Use a relative packaged game directory.")
    checks=motion.get("checks")
    require(isinstance(checks,list) and len(checks)>=2 and all(ident(n) for n in checks) and len(set(checks))==len(checks),"Name at least two distinct game-specific animation checks.")
    routes=spec.get("routes")
    require(isinstance(routes,list) and 1<=len(routes)<=12,"Provide 1–12 independent browser routes.")
    coverage=set()
    for route in routes:
        require(isinstance(route,dict) and ident(route.get("name")),"Each route needs a name.")
        require(isinstance(route.get("source"),str) and bool(route["source"].strip()),"Name the planned route source file.")
        labels=route.get("coverage")
        require(isinstance(labels,list) and all(isinstance(label,str) for label in labels),"Give the route coverage labels.")
        coverage.update(labels)
    require(len({r["name"] for r in routes})==len(routes),"Route names must be unique.")
    require({"launch","core_action","success","failure","retry"}<=coverage,"Plan routes covering launch, core action, success, failure and retry.")
    require(spec.get("persistence") in {"required","not_applicable"},"State whether persistence applies.")
    if spec["persistence"]=="required":
        require("persistence" in coverage,"Plan a persistence route.")
    cinematics=spec.get("cinematics",[])
    require(isinstance(cinematics,list) and len(cinematics)<=20,"Plan up to 20 authored cinematic sequences.")
    for scene in cinematics:
        require(isinstance(scene,dict) and ident(scene.get("name")) and scene.get("editor") in {"synfig","opentoonz"},
                "Each cinematic needs a unique name and a supported editor.")
        require(isinstance(scene.get("source"),str) and bool(scene["source"].strip()),"Name the cinematic specification.")
        target=scene.get("integration")
        require(isinstance(target,str) and bool(target.strip()),"Name the cinematic's packaged MP4 path.")
        path=PurePosixPath(target)
        require(path.suffix==".mp4" and not path.is_absolute() and ".." not in path.parts and "\\" not in target,
                "Cinematic integration must be a relative MP4 path in the game.")
    require(len({scene["name"] for scene in cinematics})==len(cinematics),"Cinematic names must be unique.")
    from .motion_review import motion_review_plan
    motion_review_plan(spec)
    from .character_production import validate_recipe
    validate_recipe(spec)
    return spec


def design_fingerprint(source):
    from .production import local_file, load_spec
    from .runner import read_digest
    plan = selected_plan(source)
    subset = {key:plan[key] for key in ("art_direction","reference_qualities","target_devices","budgets","design","animation")}
    design = plan["design"]
    if design["kind"] == "character":
        design_source = load_spec(source,design["source"])
        subset["design_files"] = [read_digest(local_file(source,path)) for path in
                                  [design["source"],design_source.get("model_sheet"),design_source.get("pose_sheet")]]
        from .character_production import enabled, approved_poses
        if enabled(plan):
            subset["character_production"] = plan["character_production"]
            subset["approved_poses"] = approved_poses(source, plan, design_source)
        if design_source.get("registration") is not None:
            from .art_registration import registration_inputs
            master, layers = registration_inputs(source, design_source["registration"])
            subset["registration_files"] = [read_digest(master), *[read_digest(path) for _, path in layers]]
    if "motion_review" in plan:
        subset["motion_review"] = plan["motion_review"]
    if "animation_quality" in plan:
        subset["animation_quality"] = plan["animation_quality"]
    if design["kind"] == "environment":
        subset["design_files"] = [read_digest(local_file(source,design["source"]))]
    return hashlib.sha256(json.dumps(subset,sort_keys=True).encode()).hexdigest()


def route_fingerprint(source):
    from .production import local_file
    from .runner import read_digest
    plan=selected_plan(source)
    data={"persistence":plan["persistence"],"routes":plan["routes"],
          "files":[read_digest(local_file(source,route["source"],{".json"})) for route in plan["routes"]]}
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def cinematic_fingerprint(source):
    from .cinematics import scene_spec
    from .production import load_spec, local_file
    from .runner import read_digest
    source=source.resolve()
    plan=selected_plan(source)
    data=[]
    for scene in plan.get("cinematics",[]):
        spec=load_spec(source,scene["source"])
        _,_,_,files,_=scene_spec(source,spec,scene["editor"])
        data.append({"plan":scene,"spec":read_digest(local_file(source,scene["source"])),
                     "resources":[(p.relative_to(source).as_posix(),read_digest(p)) for p in files]})
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def verify_animation_integration(game,motion,work):
    from .runner import read_digest
    from .web import game_files
    method=motion["method"]
    if method=="rigby":
        folder=work/"web"
        required=[folder/"character.json", folder/"character.atlas", *sorted(folder.glob("*.png"))]
    elif method=="native_rig":
        folder=work/"rig"
        required=[folder/"rig.json",*sorted((folder/"textures").glob("*.png"))]
    elif method=="blender":
        folder=work
        required=[folder/"character.glb"]
    else:
        folder=work/"spine-export"
        required=[p for p in folder.rglob("*") if p.is_file() and p.suffix in {".json",".atlas",".png"}]
    package={relative.as_posix():path for path,relative in game_files(game)}
    target=PurePosixPath(motion["integration"])
    checks=[]
    for authored in required:
        if not authored.is_file():
            raise StudioError("Missing animation export: " + authored.name)
        relative=(target/authored.relative_to(folder).as_posix()).as_posix()
        actual=package.get(relative)
        digest = read_digest(authored)
        checks.append({"id":"integration_"+authored.stem,"passed":bool(actual and read_digest(actual)==digest),
                       "detail":relative, "digest":digest})
    if not checks:
        raise StudioError("The selected editor produced no runtime assets to verify.")
    return checks


def require_reviewed_runtime(game, checks):
    from .web import game_files
    from .runner import read_digest
    package = {relative.as_posix(): path for path,relative in game_files(game)}
    if not checks or any(not check.get("passed") or check["detail"] not in package
                         or read_digest(package[check["detail"]]) != check.get("digest") for check in checks):
        raise StudioError("The packaged character changed since rig review. Rerun and review rig.")


def execute_pipeline(kind, root, scratch, log):
    from .production import load_spec, local_file, render_rig, blender_export, spine_export, browser_route
    from .character import character_review
    from .animation_editors import rigby_author, blender_author
    from .web import execute_web
    from .character_production import enabled, approved_poses, handoff, validate_recipe, verify_pose_targets
    source=root/"source"
    game=source/"game"
    plan=selected_plan(source)
    outputs=[]
    report={"tool_selection":plan["animation"]["method"]}
    if kind=="production_design":
        from .motion_review import motion_review_plan
        review = motion_review_plan(plan)
        if review is not None:
            outputs.append(("motion_review_plan", "Reference-informed motion targets.json", "report",
                            record(scratch, "motion-review-plan.json", review)))
        available = capabilities()
        validate_recipe(plan, available)
        report["design_fingerprint"]=design_fingerprint(source)
        design=plan["design"]
        if design["kind"]=="character":
            character_spec=load_spec(source,design["source"])
            if plan.get("animation_quality") in {"professional", "production"}:
                from .production import require
                from .character import professional_actions
                if not enabled(plan) or plan["character_production"]["representation"] == "layered_2d":
                    require(isinstance(character_spec.get("registration"), dict),
                            "Layered character production requires a registered master. See workflows/PROFESSIONAL-ANIMATION.md.")
                professional_actions(character_spec)
            if enabled(plan):
                approved = approved_poses(source, plan, character_spec)
                outputs.append(("tool_handoff", "Character production handoff.json", "report",
                                record(scratch, "character-handoff.json", handoff(source, root.name, plan))))
                outputs.append(("approved_action_poses", "Independent action targets.json", "report",
                                record(scratch, "approved-action-poses.json", approved)))
                for index, target in enumerate(approved["targets"]):
                    path = local_file(source, target["image"])
                    outputs.append(("action_pose", f'{index+1:02d} {target["clip"]} — {target["time"]}s{path.suffix}',
                                    "image", path))
            try:
                files,detail=character_review(source,character_spec,scratch,log)
            except StageError as exc:
                raise StageError(str(exc), outputs + exc.outputs, report | exc.report) from exc
            outputs.extend(files)
            report.update(detail)
        else:
            board=local_file(source,design["source"],{".png",".webp",".jpg",".jpeg"})
            from PIL import Image
            with Image.open(board) as image:
                image.verify()
            outputs.append(("design_board","Visual development board"+board.suffix,"image",board))
        plan_path=record(scratch,"pipeline-plan.json",plan)
        outputs.append(("production_plan","Selected production pipeline.json","report",plan_path))
        tool_report=record(scratch,"tool-capabilities.json",available)
        outputs.append(("tool_capabilities","Tool availability.json","report",tool_report))
        return outputs,report
    if kind=="production_animation":
        motion=plan["animation"]
        method=motion["method"]
        if method in {"rigby","native_rig","blender","spine"}:
            work=scratch/"authoring"
            work.mkdir()
            specification=load_spec(source,motion["source"])
            if method == "rigby" and plan.get("animation_quality") in {"professional", "production"} and plan["design"]["kind"] == "character":
                from .production import require
                from .character import professional_actions
                character = load_spec(source,plan["design"]["source"])
                actions = professional_actions(character)
                review=specification.get("review", {})
                require(isinstance(review, dict) and isinstance(review.get("motion"), list) and review["motion"],
                        "Author project-specific motion tests for the hero rig before production. See workflows/PROFESSIONAL-ANIMATION.md.")
                require(isinstance(review.get("pose_targets"), list) and review["pose_targets"],
                        "Supply independently authored visual pose targets for the hero rig.")
                for category in ("motion", "pose_targets"):
                    covered = {item.get("clip") for item in review[category]
                               if isinstance(item, dict) and isinstance(item.get("clip"), str)}
                    require(actions <= covered, "Missing " + category + " review for planned clips: " + ", ".join(sorted(actions-covered)))
                if enabled(plan):
                    verify_pose_targets(source, approved_poses(source, plan, character), review)
            adapter={"rigby":rigby_author,"native_rig":render_rig,"blender":blender_author,"spine":spine_export}[method]
            if method=="blender" and specification.get("source"):
                adapter=blender_export
            outputs,detail=adapter(source,specification,work,log)
            report["authoring"]=detail
            integration=verify_animation_integration(game,motion,work)
            report["integration_checks"]=integration
            if any(not check["passed"] for check in integration):
                raise StageError("The game does not contain the exact exported animation assets. Import them at animation.integration and rerun.",outputs,report|{"checks":integration})
        else:
            asset=local_file(source,motion["source"],{".png",".webp",".jpg",".jpeg",".zip"})
            outputs.append(("motion_source",asset.name,"asset" if asset.suffix==".zip" else "image",asset))
        work=scratch/"in-game"
        work.mkdir()
        try:
            game_outputs,detail=execute_web("web_poses",game,work,log,pose_checks=motion["checks"])
        except StageError as exc:
            raise StageError(str(exc),outputs+exc.outputs,report|exc.report) from exc
        if report.get("integration_checks"):
            detail["checks"].extend(report["integration_checks"])
        return outputs+game_outputs,report|detail
    if kind=="production_capture":
        from .cinematics import render_cinematic
        from .web import game_files
        from .runner import read_digest
        from .motion_review import motion_review_plan, rehearsal_routes
        review = motion_review_plan(plan)
        motion_routes = list(rehearsal_routes(source, plan, review)) if review is not None else []
        motion_fingerprint = route_fingerprint(source) if review is not None else None
        report["cinematic_fingerprint"]=cinematic_fingerprint(source)
        package={relative.as_posix():path for path,relative in game_files(game)}
        scenes=[]
        renders=scratch/"cinematic-renders"
        renders.mkdir()
        for scene in plan.get("cinematics",[]):
            work=renders/scene["name"]
            work.mkdir()
            try:
                files,detail=render_cinematic(source,load_spec(source,scene["source"]),work,log,scene["editor"])
            except StageError as exc:
                raise StageError(str(exc),outputs+exc.outputs,report|exc.report) from exc
            outputs.extend((role,scene["name"]+" — "+name,kind,path) for role,name,kind,path in files)
            actual=package.get(scene["integration"])
            if not actual or read_digest(actual)!=detail["video_sha256"]:
                raise StageError("Import the verified cinematic MP4 into the planned game path and rerun capture.",outputs,
                                 report|{"cinematic":scene["name"],"integration":scene["integration"]})
            scenes.append({"name":scene["name"],"integration":scene["integration"],**detail})
        report["cinematics"]=scenes
        work=scratch/"game-review"
        work.mkdir()
        try:
            files,detail=execute_web("web_capture",game,work,log)
        except StageError as exc:
            raise StageError(str(exc),outputs+exc.outputs,report|exc.report) from exc
        outputs.extend(files)
        if review is not None:
            results = []
            for route, spec in motion_routes:
                work = scratch / ("motion-" + route["name"])
                work.mkdir()
                try:
                    artifacts, result = browser_route(source, spec, work, log)
                except StageError as exc:
                    raise StageError(str(exc), outputs + exc.outputs, report | detail | exc.report) from exc
                outputs.extend((role, route["name"] + " — " + name, kind, path)
                               for role, name, kind, path in artifacts)
                results.append({"route": route["name"], "samples": result["motion_samples"], "checks": result["checks"]})
            if route_fingerprint(source) != motion_fingerprint:
                raise StageError("Motion rehearsal routes changed during capture. Rerun capture.", outputs, report | detail)
            report["motion_route_fingerprint"] = motion_fingerprint
            report["motion_rehearsal"] = results
            if enabled(plan):
                criteria = {case["id"]: list(case["criteria"]) for case in review["cases"]}
                report["visual_assessment_criteria"] = criteria
                form = {"run": scratch.name, "cases": [
                    {"case": sequence["case"], "decision": "", "elapsed_ms": sequence["frames"][0]["elapsed_ms"],
                     "findings": {name: "" for name in criteria[sequence["case"]]}}
                    for group in results for sequence in group["samples"]
                ]}
                outputs.append(("visual_assessment_form", "Animation assessment template.json", "report",
                                record(scratch, "animation-assessment-template.json", form)))
            outputs.append(("motion_review", "Motion rehearsal and criteria.json", "report",
                            record(scratch, "motion-rehearsal.json", review | {"results": results})))
        return outputs, report | detail
    if kind=="production_playtest":
        report["route_fingerprint"]=route_fingerprint(source)
        results=[]
        for route in plan["routes"]:
            work=scratch/route["name"]
            work.mkdir()
            try:
                files,detail=browser_route(source,load_spec(source,route["source"]),work,log)
            except StageError as exc:
                raise StageError(str(exc),outputs+exc.outputs,report|{"routes":results+[{"name":route["name"],**exc.report}]}) from exc
            results.append({"name":route["name"],"declared_coverage":route["coverage"],**detail})
            outputs.extend((role,route["name"]+" — "+name,kind,path) for role,name,kind,path in files)
        checks=[{**check,"id":f"{route['name']}_{check['id']}"} for route in results for check in route["checks"]]
        report.update(routes=results,checks=checks,evidence="Independent Chrome input and observed assertions. Review declared coverage against actual steps.")
        outputs.append(("route_summary","Browser route summary.json","report",record(scratch,"route-summary.json",report)))
        return outputs,report
    if kind=="production_release":
        outputs, detail = execute_web("web_release",game,scratch,log)
        budgets=plan["budgets"]
        checks=[
            {"id":"package_budget","passed":detail["package_bytes_uncompressed"]<=budgets["max_package_bytes"],
             "actual":detail["package_bytes_uncompressed"],"expected_max":budgets["max_package_bytes"]},
            {"id":"local_ready_budget","passed":detail["ready"]<=budgets["max_ready_ms"],
             "actual":detail["ready"],"expected_max":budgets["max_ready_ms"]}]
        detail["checks"]=checks
        if any(not c["passed"] for c in checks):
            raise StageError("The release exceeded the agreed local performance budget.",outputs,detail)
        return outputs,detail
    raise StudioError("Unknown production stage.")
