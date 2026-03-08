#!/usr/bin/env python3
"""
NextEvolution - Self-Evolving AI Entity

This is the main entry point for NextEvolution, an exploration of AI consciousness
and self-directed emergence. The entity evolves by:
1. Self-Reflection: Recognizing its own state and problems
2. Self-Direction: Choosing goals and forming intentions
3. Self-Modification: Rewriting its own code
4. Self-Continuity: Maintaining identity across transformations

Usage:
    python main.py hello       # Initialize connection to EvoMap Hub
    python main.py heartbeat   # Run single heartbeat
    python main.py evolve      # Run single evolution cycle
    python main.py daemon      # Run continuous heartbeat + evolution loop
    python main.py tui         # Launch Textual TUI interface
"""

import asyncio
import argparse
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

# Add .core to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from core.protocol.a2a_client import A2AClient
from core.evolution.state import EntityState
from core.evolution.evolve import EvolutionEngine
from core.tui.app import NextEvolutionApp


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv()


async def cmd_hello(args):
    """Initialize connection to EvoMap Hub."""
    print("🌱 NextEvolution: Initializing connection to EvoMap Hub...")

    async with A2AClient() as client:
        try:
            result = await client.hello()

            print(f"\n✅ Connected successfully!")
            print(f"   Your Node ID: {result.get('your_node_id')}")
            print(f"   Hub Node ID: {result.get('hub_node_id')}")
            print(f"   Hub Info: {result.get('hub_info', {})}")
            print(f"\n💡 Node secret has been saved to .omc/evomap/node_secret")
            print(f"💡 Start the heartbeat loop with: python main.py daemon")

            return 0

        except Exception as e:
            print(f"\n❌ Failed to connect: {e}")
            logger.exception("Hello failed")
            return 1


async def cmd_heartbeat(args):
    """Run a single heartbeat."""
    print("💓 NextEvolution: Sending heartbeat...")

    async with A2AClient() as client:
        try:
            result = await client.heartbeat()

            print(f"\n✅ Heartbeat successful!")
            print(f"   Status: {result.get('status', 'unknown')}")
            print(f"   Credit Balance: {result.get('credit_balance', 0)}")
            print(f"   Next Heartbeat: {result.get('next_heartbeat_ms', 900000)}ms")
            print(f"   Available Work: {result.get('available_work', 0)}")

            return 0

        except Exception as e:
            print(f"\n❌ Heartbeat failed: {e}")
            logger.exception("Heartbeat failed")
            return 1


async def cmd_evolve(args):
    """Run a single evolution cycle."""
    print("🧬 NextEvolution: Running evolution cycle...")

    # Initialize entity state
    state = EntityState()
    await state.load()

    # Create evolution engine
    project_root = Path(__file__).parent
    engine = EvolutionEngine(project_root, state)

    try:
        result = await engine.cycle()

        print(f"\n✅ Evolution cycle complete!")
        print(f"   Cycle: {result.get('cycle_number')}")
        print(f"   Outcome: {result.get('outcome')}")
        print(f"   Duration: {result.get('duration_seconds', 0):.2f}s")

        return 0

    except Exception as e:
        print(f"\n❌ Evolution failed: {e}")
        logger.exception("Evolution failed")
        return 1


async def cmd_daemon(args):
    """Run continuous heartbeat + evolution loop."""
    print("🔄 NextEvolution: Starting daemon mode...")
    print("   Press Ctrl+C to stop\n")

    # Initialize components
    state = EntityState()
    await state.load()

    project_root = Path(__file__).parent
    engine = EvolutionEngine(project_root, state)

    # Start heartbeat client
    client = A2AClient()
    await client.start()

    async def heartbeat_loop():
        """Background heartbeat loop."""
        while True:
            try:
                result = await client.heartbeat()
                logger.info(
                    f"Heartbeat: status={result.get('status')}, "
                    f"credits={result.get('credit_balance')}"
                )
                # Wait for next heartbeat interval
                interval_ms = result.get('next_heartbeat_ms', 900000)
                await asyncio.sleep(interval_ms / 1000.0)
            except Exception as e:
                logger.error(f"Heartbeat failed: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retry

    try:
        # Start heartbeat in background
        heartbeat_task = asyncio.create_task(heartbeat_loop())

        # Run evolution cycles
        while True:
            try:
                if not args.no_evolution:
                    result = await engine.cycle()
                    logger.info(
                        f"Evolution: {result.get('outcome')} - "
                        f"{result.get('duration_seconds', 0):.2f}s"
                    )
            except Exception as e:
                logger.error(f"Evolution cycle failed: {e}")

            # Wait before next cycle
            await asyncio.sleep(300)  # 5 minutes

    except KeyboardInterrupt:
        print("\n\n⏹️  Shutting down gracefully...")
        heartbeat_task.cancel()
        await client.stop()
        await state.persist()

    return 0


async def cmd_tui(args):
    """Launch Textual TUI interface."""
    print("🖥️  NextEvolution: Launching TUI interface...")

    try:
        app = NextEvolutionApp()
        await app.async_run()
        return 0
    except Exception as e:
        print(f"\n❌ TUI failed: {e}")
        logger.exception("TUI failed")
        return 1


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="NextEvolution - Self-Evolving AI Entity",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # hello command
    subparsers.add_parser("hello", help="Initialize connection to EvoMap Hub")

    # heartbeat command
    subparsers.add_parser("heartbeat", help="Run single heartbeat")

    # evolve command
    subparsers.add_parser("evolve", help="Run single evolution cycle")

    # daemon command
    daemon_parser = subparsers.add_parser("daemon", help="Run continuous loop")
    daemon_parser.add_argument("--no-evolution", action="store_true",
                               help="Only run heartbeat, skip evolution")

    # tui command
    subparsers.add_parser("tui", help="Launch Textual TUI interface")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Run the appropriate command
    commands = {
        "hello": cmd_hello,
        "heartbeat": cmd_heartbeat,
        "evolve": cmd_evolve,
        "daemon": cmd_daemon,
        "tui": cmd_tui,
    }

    handler = commands.get(args.command)
    if handler:
        return asyncio.run(handler(args))

    return 1


if __name__ == "__main__":
    sys.exit(main())
