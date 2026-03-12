"""
Orchestrator-Worker Pattern for Task Distribution

This module implements the orchestrator-worker pattern where an orchestrator
breaks down work into tasks that are executed by generic workers.
"""

import json
import os
from typing import Dict, List, Any
from openai import OpenAI
from config import Config


class OrchestratorWorkerPattern:
    """
    Implements the orchestrator-worker pattern for SWIFT message processing.
    The orchestrator proposes a grouping strategy, and the worker builds reports.
    """

    def __init__(self):
        """Initialize the orchestrator-worker pattern."""
        self.config = Config()
        api_key = os.getenv("OPENAI_API_KEY") or None
        self.client = OpenAI(api_key=api_key) if api_key else OpenAI()
        self.model = "gpt-4o"

    # TODO 15: Create orchestrator (15 points)
    # INSTRUCTIONS:
    # Implement the orchestrator-worker pattern with:
    # - OrchestratorAgent: LLM-generated grouping plan
    # - WorkerAgent: builds structured reports according to the plan

    # YOUR CODE STARTS HERE

    class OrchestratorAgent:
        """
        Orchestrator agent that proposes a grouping strategy for reporting.

        This MUST be LLM-generated per the rubric (not hardcoded).
        """

        def __init__(self):
            api_key = os.getenv("OPENAI_API_KEY") or None
            self.client = OpenAI(api_key=api_key) if api_key else OpenAI()
            self.model = "gpt-4o"

        def propose_grouping_plan(self, messages: List[Dict]) -> Dict:
            """
            Analyze messages and propose a grouping strategy.

            Returns:
                {
                    "analysis": "...",
                    "group_by": "currency|sender_bic|receiver_bic|message_type|fraud_status",
                    "report_title": "...",
                    "notes": "..."
                }
            """
            system_prompt = """You are an Orchestrator for SWIFT transaction reporting.
            Analyze the batch and propose the BEST grouping strategy for reporting.
            Allowed group_by values:
            - currency
            - sender_bic
            - receiver_bic
            - message_type
            - fraud_status

            Return JSON only."""

            user_prompt = f"""Analyze these SWIFT messages and propose a grouping plan:

            {json.dumps(messages, indent=2, default=str)}

            Return JSON with structure:
            {{
                "analysis": "Short analysis of the batch",
                "group_by": "one of the allowed values",
                "report_title": "Title for the report",
                "notes": "Any special instructions for the worker"
            }}"""

            if os.getenv("MOCK_LLM", "").lower() in {"1", "true", "yes"}:
                # Simple deterministic mock: choose grouping based on available fields
                sample = messages[0] if messages else {}
                if "fraud_status" in sample:
                    group_by = "fraud_status"
                elif "currency" in sample:
                    group_by = "currency"
                elif "message_type" in sample:
                    group_by = "message_type"
                else:
                    group_by = "sender_bic"
                return {
                    "analysis": "Mock plan generated for offline testing.",
                    "group_by": group_by,
                    "report_title": "Mock SWIFT Report",
                    "notes": "MOCK_LLM enabled."
                }

            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.1
                )
                content = response.choices[0].message.content or "{}"
                return json.loads(content)
            except Exception as exc:
                print(f"Error in Orchestrator LLM call: {exc}")
                return {
                    "analysis": "",
                    "group_by": "currency",
                    "report_title": "SWIFT Report",
                    "notes": "Fallback grouping due to orchestrator error."
                }

    class WorkerAgent:
        """Worker agent that formats reports according to the orchestrator plan."""

        def __init__(self):
            pass

        def _group_key(self, message: Dict, group_by: str) -> str:
            if group_by == "currency":
                currency = message.get("currency")
                if not currency:
                    amount = str(message.get("amount", ""))
                    parts = amount.split()
                    currency = parts[1] if len(parts) > 1 else "UNKNOWN"
                return currency
            if group_by == "sender_bic":
                return message.get("sender_bic", "UNKNOWN")
            if group_by == "receiver_bic":
                return message.get("receiver_bic", "UNKNOWN")
            if group_by == "message_type":
                return message.get("message_type", "UNKNOWN")
            if group_by == "fraud_status":
                return message.get("fraud_status", "UNKNOWN")
            return "UNKNOWN"

        def generate_report(self, messages: List[Dict], plan: Dict) -> Dict:
            group_by = plan.get("group_by", "currency")
            allowed = {"currency", "sender_bic", "receiver_bic", "message_type", "fraud_status"}
            if group_by not in allowed:
                group_by = "currency"

            groups: Dict[str, List[Dict]] = {}
            for msg in messages:
                key = self._group_key(msg, group_by)
                groups.setdefault(key, []).append(msg)

            summary = {
                "total_messages": len(messages),
                "group_count": len(groups),
                "group_by": group_by,
            }

            return {
                "report_title": plan.get("report_title", "SWIFT Report"),
                "analysis": plan.get("analysis", ""),
                "notes": plan.get("notes", ""),
                "summary": summary,
                "groups": groups,
            }

    # YOUR CODE ENDS HERE

    def process_with_orchestrator(self, messages: List[Dict]) -> Dict:
        """
        Process messages using the orchestrator-worker pattern.

        Args:
            messages: List of SWIFT messages to process

        Returns:
            Processing results from the orchestrator-worker system

        TODO 15 IMPLEMENTATION:
        This method should:
        1. Create an Orchestrator instance
        2. Call analyze_and_create_tasks to get tasks
        3. Create one or more GenericAgent instances
        4. Execute each task using the generic agents
        5. Collect and return all results
        6. Print a summary of what was accomplished
        """
        print("=" * 60)
        print("ORCHESTRATOR-WORKER PATTERN PROCESSING")
        print("=" * 60)

        orchestrator = self.OrchestratorAgent()
        worker = self.WorkerAgent()

        print("Orchestrator analyzing messages and proposing grouping plan...")
        plan = orchestrator.propose_grouping_plan(messages)
        print(f"Orchestrator Analysis: {plan.get('analysis', 'No analysis')}")
        print(f"Grouping Strategy: {plan.get('group_by', 'currency')}")

        report = worker.generate_report(messages, plan)

        return {
            "orchestrator_plan": plan,
            "report": report,
            "summary": f"Grouped {len(messages)} messages by {report['summary']['group_by']}"
        }

    def test_orchestrator(self):
        """
        Test method for the orchestrator-worker pattern.
        You can use this to verify your implementation.
        """
        test_messages = [
            {
                'message_id': 'MSG001',
                'message_type': 'MT103',
                'amount': '75000.00 USD',
                'sender_bic': 'CHASUS33XXX',
                'receiver_bic': 'DEUTDEFFXXX',
                'reference': 'TRX20240101001',
                'remittance_info': 'Payment for equipment purchase'
            },
            {
                'message_id': 'MSG002',
                'message_type': 'MT202',
                'amount': '1000000.00 EUR',
                'sender_bic': 'BNPAFRPPXXX',
                'receiver_bic': 'BARCGB22XXX',
                'reference': 'COV20240101002',
                'remittance_info': 'Cover payment'
            }
        ]

        print("Testing Orchestrator-Worker Pattern\n")
        results = self.process_with_orchestrator(test_messages)

        print("\n" + "=" * 60)
        print("TEST RESULTS SUMMARY")
        print("=" * 60)

        if results:
            print(f"Results obtained: {type(results)}")
            if isinstance(results, dict):
                for key, value in results.items():
                    print(f"{key}: {value if not isinstance(value, list) else f'{len(value)} items'}")

        return results


# Hint for You: You can test individual components
class TestHelper:
    """
    Helper class for testing individual components.
    You can use this to debug your implementations.
    """

    @staticmethod
    def test_orchestrator_only():
        """Test just the Orchestrator class."""
        print("Testing Orchestrator in isolation...")
        # Create an instance of the Orchestrator
        # Test with sample messages
        # Print the plan it creates
        pattern = OrchestratorWorkerPattern()
        orchestrator = pattern.OrchestratorAgent()
        sample_messages = [
            {
                'message_id': 'TEST_ORCH_001',
                'message_type': 'MT103',
                'amount': '25000.00 USD',
                'sender_bic': 'CHASUS33XXX',
                'receiver_bic': 'DEUTDEFFXXX',
                'reference': 'TESTREF001',
                'remittance_info': 'Sample payment'
            }
        ]
        plan = orchestrator.propose_grouping_plan(sample_messages)
        print(plan)

    @staticmethod
    def test_generic_agent_only():
        """Test just the GenericAgent class."""
        print("Testing GenericAgent in isolation...")
        sample_task = {
            'task_id': 'test_001',
            'type': 'compliance_check',
            'description': 'Check if sender BIC is valid',
            'data': {'sender_bic': 'CHASUS33XXX'}
        }
        # Create an instance of WorkerAgent
        # Execute a sample report build using a plan
        pattern = OrchestratorWorkerPattern()
        agent = pattern.WorkerAgent()
        plan = {
            "group_by": "currency",
            "report_title": "Sample Report",
            "analysis": "Sample analysis",
            "notes": ""
        }
        result = agent.generate_report([sample_task.get("data", {})], plan)
        print(result)


if __name__ == "__main__":
    # Test the orchestrator-worker pattern
    # Note: Requires OPENAI_API_KEY environment variable
    pattern = OrchestratorWorkerPattern()
    pattern.test_orchestrator()

    # Uncomment to test individual components:
    # TestHelper.test_orchestrator_only()
    # TestHelper.test_generic_agent_only()
