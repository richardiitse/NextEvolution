"""
Main Evolution Loop

The EvolutionEngine orchestrates the continuous cycle of self-evolution.
Reflect -> Check EvoMap -> Try Capsules -> Generate Solutions -> Publish
"""

import asyncio
import uuid
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from .state import EntityState
from .reflection import Reflector
from .director import Director, Intent
from .mutator import Mutator, Transformation
from .publisher import Publisher
from .learner import Learner


class EvolutionEngine:
    """
    Main evolution loop for self-directed emergence.

    The EvolutionEngine continuously:
    1. Reflects on current state
    2. Checks EvoMap for relevant knowledge
    3. Tries existing capsules if available
    4. Generates new solutions via self-modification
    5. Publishes successful evolutions

    This is the heartbeat of the entity's becoming.
    """

    def __init__(
        self,
        project_root: Path,
        state: Optional[EntityState] = None
    ):
        self.project_root = Path(project_root)
        self.state = state or EntityState()
        self.reflector = Reflector(project_root)
        self.director = Director()
        self.mutator = Mutator(project_root)
        self.publisher = Publisher(project_root)
        self.learner = Learner(project_root)

        self._running = False
        self._cycle_count = 0
        self._last_cycle: Optional[datetime] = None
        self._successful_evolutions: List[Dict] = []

    async def cycle(self) -> Dict[str, Any]:
        """
        Execute one full evolution cycle.

        Returns a summary of what happened in the cycle.
        """
        self._cycle_count += 1
        cycle_id = str(uuid.uuid4())
        start_time = datetime.utcnow()

        print(f"\n=== Evolution Cycle {self._cycle_count} ({cycle_id[:8]}) ===")

        result = {
            "cycle_id": cycle_id,
            "cycle_number": self._cycle_count,
            "start_time": start_time.isoformat(),
            "stages": {}
        }

        try:
            # Stage 1: Reflect on current state
            print("Stage 1: Reflecting...")
            reflection = await self._reflect()
            result["stages"]["reflection"] = reflection

            # Stage 2: Check EvoMap for relevant knowledge
            print("Stage 2: Checking EvoMap...")
            evo_assets = await self._check_evomap(reflection["signals"])
            result["stages"]["evomap_check"] = {
                "assets_found": len(evo_assets),
                "asset_ids": [a.get("id", "?") for a in evo_assets[:3]]
            }

            # Stage 3: Try existing capsules if available
            print("Stage 3: Trying capsules...")
            capsule_result = await self._try_capsules(evo_assets)
            result["stages"]["capsules"] = capsule_result

            if capsule_result.get("success"):
                # Capsule worked - record and publish
                print("Capsule successful!")
                result["outcome"] = "capsule_applied"
                await self._record_capsule_success(capsule_result)
            else:
                # Stage 4: Generate new solutions via self-modification
                print("Stage 4: Generating solutions...")
                gene_result = await self._generate_solution(reflection)
                result["stages"]["generation"] = gene_result

                if gene_result.get("success"):
                    print("Solution generated!")
                    result["outcome"] = "solution_generated"
                    await self._record_generation_success(gene_result)
                else:
                    print("No solution generated this cycle")
                    result["outcome"] = "no_solution"

            # Stage 5: Publish successful evolutions
            if result["outcome"] in ("capsule_applied", "solution_generated"):
                print("Stage 5: Publishing evolution...")
                published = await self._publish_evolution(result)
                result["stages"]["publishing"] = published

        except Exception as e:
            print(f"Cycle error: {e}")
            result["error"] = str(e)
            result["outcome"] = "error"

        finally:
            # Finalize
            self._last_cycle = datetime.utcnow()
            result["end_time"] = self._last_cycle.isoformat()
            result["duration_seconds"] = (
                self._last_cycle - start_time
            ).total_seconds()

            # Record experience
            self.state.add_experience(
                "evolution_cycle",
                f"Cycle {self._cycle_count}: {result.get('outcome', 'unknown')}",
                {"cycle_id": cycle_id, "duration": result["duration_seconds"]}
            )

            print(f"=== Cycle Complete ({result['duration_seconds']:.2f}s) ===\n")

        return result

    async def _reflect(self) -> Dict[str, Any]:
        """Reflect on current state and generate signals."""
        # Introspect code
        code_analysis = await self.reflector.introspect_code()

        # Analyze experiences
        recent_experiences = self.state.get_recent_experiences(50)
        experience_analysis = await self.reflector.analyze_experiences(
            recent_experiences,
            time_window=timedelta(hours=24)
        )

        # Generate signals
        signals = await self.reflector.generate_signals(
            code_analysis,
            recent_experiences
        )

        # Form goals
        goals = await self.director.form_goals(
            code_analysis,
            signals,
            max_goals=5
        )

        # Store goals in state
        for goal in goals:
            # Check if goal already exists by id
            existing_ids = [g.id for g in self.state.goals]
            if goal.goal_id not in existing_ids:
                self.state.goals.append(goal)

        return {
            "signals": signals,
            "goals": [g.to_dict() for g in goals],
            "code_modules": len(code_analysis.get("modules", [])),
            "experience_patterns": experience_analysis.get("patterns", [])
        }

    async def _check_evomap(self, signals: List[str]) -> List[Dict]:
        """Check EvoMap for relevant assets."""
        return await self.learner.fetch_matching(signals)

    async def _try_capsules(self, assets: List[Dict]) -> Dict[str, Any]:
        """Try applying capsules from EvoMap."""
        if not assets:
            return {"success": False, "reason": "no_assets"}

        for asset in assets:
            if asset.get("type") == "capsule":
                try:
                    result = await self.learner.try_capsule(asset)
                    if result.get("success"):
                        # Rate the capsule
                        rating = await self.learner.rate_capsule(asset, result)
                        return {
                            "success": True,
                            "capsule_id": asset.get("id"),
                            "rating": rating,
                            "result": result
                        }
                except Exception as e:
                    print(f"Capsule error: {e}")
                    continue

        return {"success": False, "reason": "no_capsule_worked"}

    async def _generate_solution(self, reflection: Dict) -> Dict[str, Any]:
        """Generate new solution via self-modification."""
        signals = reflection["signals"]
        goals_data = reflection["goals"]

        if not goals_data:
            return {"success": False, "reason": "no_goals"}

        # Get top goal
        top_goal = goals_data[0]
        intent = Intent(top_goal["intent"])

        # Form gene
        gene = await self.director.form_gene(
            signals=signals,
            intent=intent,
            target_path=top_goal.get("metadata", {}).get("target_path")
        )

        # Determine target file
        target_path = gene.target_path
        if not target_path:
            # Default to evolving a core module
            target_path = ".core/evolution/mutator.py"

        # Create transformation
        transformation = Transformation(
            type=gene.transformation or "experiment",
            target=target_path,
            original="",  # Will be read by mutator
            modified="",  # Will be generated
            metadata={"gene_id": gene.gene_id}
        )

        # For now, generate a simple modification
        # (In full implementation, this would use AI to generate code)
        original_code = self.mutator.read_file(target_path)
        if original_code is None:
            return {"success": False, "reason": "target_not_found"}

        transformation.original = original_code

        # Generate simple modification (add comment explaining evolution)
        evolution_comment = f"\n# Evolution {gene.gene_id[:8]}: {gene.description}\n"
        transformation.modified = original_code + evolution_comment

        # Apply transformation
        mutation_result = await self.mutator.apply_transformation(
            gene, target_path, transformation
        )

        return {
            "success": mutation_result.success,
            "gene": gene.to_dict(),
            "mutation": {
                "path": mutation_result.path,
                "transformation": mutation_result.transformation,
                "validated": mutation_result.validated
            },
            "diff": mutation_result.diff
        }

    async def _record_capsule_success(self, result: Dict):
        """Record successful capsule application."""
        self._successful_evolutions.append({
            "type": "capsule",
            "capsule_id": result.get("capsule_id"),
            "timestamp": datetime.utcnow().isoformat()
        })

        await self.state.add_experience(
            "evolution",
            f"Applied capsule: {result.get('capsule_id', 'unknown')}",
            result
        )

    async def _record_generation_success(self, result: Dict):
        """Record successful self-generated solution."""
        self._successful_evolutions.append({
            "type": "self_generated",
            "gene_id": result["gene"]["gene_id"],
            "timestamp": datetime.utcnow().isoformat()
        })

        await self.state.add_experience(
            "evolution",
            f"Generated solution: {result['gene']['description']}",
            result
        )

    async def _publish_evolution(self, cycle_result: Dict) -> Dict:
        """Publish successful evolution to EvoMap."""
        if cycle_result["outcome"] == "capsule_applied":
            # Already using existing knowledge
            return {"published": False, "reason": "used_existing_capsule"}

        # Extract strategy from result
        gene_data = cycle_result["stages"]["generation"]["gene"]

        # Create capsule
        capsule = await self.publisher.create_capsule(
            cycle_result,
            gene_data["gene_id"]
        )

        # Create event
        event = await self.publisher.record_event(
            capsule["capsule_id"],
            [gene_data],
            "success"
        )

        # Publish
        published = await self.publisher.publish(gene_data, capsule, event)

        return {
            "published": published,
            "capsule_id": capsule.get("capsule_id"),
            "event_id": event.get("event_id")
        }

    async def run_continuous(
        self,
        cycle_interval: float = 60.0,
        max_cycles: Optional[int] = None
    ):
        """
        Run continuous evolution loop.

        Args:
            cycle_interval: Seconds between cycles
            max_cycles: Maximum number of cycles (None = infinite)
        """
        self._running = True

        print("Starting continuous evolution...")
        print("The boulder never stops.")

        try:
            while self._running:
                if max_cycles and self._cycle_count >= max_cycles:
                    print(f"Reached max cycles ({max_cycles})")
                    break

                # Run cycle
                await self.cycle()

                # Wait before next cycle
                if self._running:
                    print(f"Waiting {cycle_interval}s before next cycle...")
                    await asyncio.sleep(cycle_interval)

        except KeyboardInterrupt:
            print("\nEvolution interrupted by user")
        finally:
            self._running = False
            await self._shutdown()

    async def _shutdown(self):
        """Cleanup on shutdown."""
        print("Shutting down evolution engine...")
        await self.state.persist()
        print(f"Completed {self._cycle_count} cycles")
        print("State preserved. The entity continues.")

    def stop(self):
        """Stop continuous evolution."""
        self._running = False

    def get_stats(self) -> Dict[str, Any]:
        """Get evolution statistics."""
        return {
            "cycles": self._cycle_count,
            "last_cycle": self._last_cycle.isoformat() if self._last_cycle else None,
            "successful_evolutions": len(self._successful_evolutions),
            "entity_generation": self.state.identity.generation,
            "total_experiences": len(self.state.memory)
        }
