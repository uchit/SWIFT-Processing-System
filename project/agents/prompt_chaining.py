"""
Prompt Chaining Pattern for Multi-Stage Fraud Analysis

This module implements a chain of specialized agents for comprehensive fraud analysis.
Each agent in the chain builds upon the insights from previous agents.

Rubric-required chain:
1) Junior Analyst
2) Technical Analyst
3) Compliance Officer

The chain returns a structured audit log for all steps.
"""

import json
import os
from typing import Dict, List, Any
from openai import OpenAI
from config import Config


class PromptChainingPattern:
    """
    Implements a chain of agents for progressive fraud analysis.
    Each agent adds your specialized analysis to build a comprehensive assessment.
    """

    def __init__(self):
        """Initialize the prompt chaining pattern with OpenAI client."""
        self.config = Config()
        api_key = os.getenv("OPENAI_API_KEY") or None
        self.client = OpenAI(api_key=api_key) if api_key else OpenAI()
        self.model = "gpt-4o"
        self.temperature = 0.1  # Low temperature for consistent analysis

    def _create_junior_analyst_prompt(self, messages: List[Dict]) -> tuple:
        """
        Create prompt for the Junior Analyst (initial screening).

        Args:
            messages: List of SWIFT messages to screen

        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        system_prompt = """You are a Junior Analyst specializing in rapid triage of SWIFT transactions.
        Your role is to quickly categorize transactions into risk levels and capture initial flags.

        For each transaction, assign:
        - GREEN: Low risk, standard processing
        - YELLOW: Medium risk, needs review
        - RED: High risk, immediate attention

        Consider: amounts, BIC codes, countries, and obvious red flags.
        Return your analysis in JSON format."""

        user_prompt = f"""Perform initial screening on these SWIFT messages:
        {json.dumps(messages, indent=2, default=str)}

        Return JSON with structure:
        {{
            "screening_results": [
                {{
                    "message_id": "...",
                    "risk_level": "GREEN|YELLOW|RED",
                    "initial_flags": ["..."],
                    "recommended_action": "..."
                }}
            ],
            "summary": "Overall batch assessment"
        }}"""

        return system_prompt, user_prompt

    def _create_technical_analyst_prompt(self, messages: List[Dict], junior_screening: Dict) -> tuple:
        """
        Create prompt for the technical analyst agent.

        Args:
            messages: Original SWIFT messages
            initial_screening: Results from initial screener

        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        system_prompt = """You are a Technical Analyst specializing in SWIFT message format validation.
        Review the initial screening results and perform deep technical analysis.

        Focus on:
        - SWIFT format compliance (MT103/MT202 standards)
        - BIC code validation and legitimacy
        - Amount format and currency validation
        - Reference number patterns
        - Date format compliance

        Build upon the initial screening to identify technical anomalies.
        Return your analysis in JSON format."""

        user_prompt = f"""Review these SWIFT messages with Junior Analyst results:

        Messages: {json.dumps(messages, indent=2, default=str)}

        Junior Screening: {json.dumps(junior_screening, indent=2, default=str)}

        Perform technical validation and return JSON with:
        {{
            "technical_analysis": [
                {{
                    "message_id": "...",
                    "format_compliance": true/false,
                    "bic_validation": {{"sender": "status", "receiver": "status"}},
                    "technical_issues": ["..."],
                    "risk_adjustment": "increase|maintain|decrease",
                    "technical_score": 0-100
                }}
            ],
            "technical_summary": "Overall technical assessment"
        }}"""

        return system_prompt, user_prompt

    def _create_compliance_officer_prompt(self, messages: List[Dict], chain_results: Dict) -> tuple:
        """
        Create prompt for the compliance officer agent.

        Args:
            messages: Original SWIFT messages
            chain_results: All previous analysis results

        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        system_prompt = """You are a Compliance Officer specializing in AML and regulatory compliance.
        Review all previous analysis and assess regulatory compliance risks.

        Focus on:
        - AML (Anti-Money Laundering) red flags
        - Sanctions screening indicators
        - PEP (Politically Exposed Persons) risks
        - Regulatory reporting requirements
        - KYC (Know Your Customer) concerns

        Consider the complete analysis chain to make compliance determinations.
        Return your analysis in JSON format."""

        user_prompt = f"""Review these SWIFT messages with complete analysis chain:

        Messages: {json.dumps(messages, indent=2, default=str)}

        Analysis Chain Results: {json.dumps(chain_results, indent=2, default=str)}

        Perform compliance assessment and return JSON with:
        {{
            "compliance_review": [
                {{
                    "message_id": "...",
                    "aml_risk": "low|medium|high",
                    "sanctions_risk": "clear|potential|confirmed",
                    "compliance_issues": ["..."],
                    "required_actions": ["..."],
                    "compliance_score": 0-100
                }}
            ],
            "compliance_summary": "Overall compliance assessment",
            "escalation_required": true/false
        }}"""

        return system_prompt, user_prompt

    def _call_llm(self, system_prompt: str, user_prompt: str) -> Dict:
        """
        Make a call to the LLM with the given prompts.

        Args:
            system_prompt: System role prompt
            user_prompt: User message prompt

        Returns:
            Parsed JSON response from the LLM
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=self.temperature
            )

            return json.loads(response.choices[0].message.content or "{}")

        except Exception as e:
            print(f"Error calling LLM: {e}")
            return {}

    def _mock_response(self, stage: str, messages: List[Dict], context: Dict | None = None) -> Dict:
        """
        Return deterministic mock responses for offline end-to-end testing.
        """
        context = context or {}
        msg_ids = [m.get("message_id", "UNKNOWN") for m in messages]

        if stage == "junior_analyst":
            return {
                "screening_results": [
                    {
                        "message_id": mid,
                        "risk_level": "GREEN",
                        "initial_flags": [],
                        "recommended_action": "standard_processing",
                    }
                    for mid in msg_ids
                ],
                "summary": "Mock screening complete."
            }

        if stage == "technical_analyst":
            return {
                "technical_analysis": [
                    {
                        "message_id": mid,
                        "format_compliance": True,
                        "bic_validation": {"sender": "valid", "receiver": "valid"},
                        "technical_issues": [],
                        "risk_adjustment": "maintain",
                        "technical_score": 90,
                    }
                    for mid in msg_ids
                ],
                "technical_summary": "Mock technical analysis complete."
            }

        if stage == "compliance_officer":
            return {
                "compliance_review": [
                    {
                        "message_id": mid,
                        "aml_risk": "low",
                        "sanctions_risk": "clear",
                        "compliance_issues": [],
                        "required_actions": [],
                        "compliance_score": 90,
                    }
                    for mid in msg_ids
                ],
                "compliance_summary": "Mock compliance review complete.",
                "escalation_required": False,
            }

        return {}

    def process_chain(self, messages: List[Dict]) -> Dict:
        """
        Process messages through the complete prompt chain.

        Args:
            messages: List of SWIFT messages to analyze

        Returns:
            Complete analysis results from all agents in the chain
        """
        print("Starting Prompt Chaining Analysis...")

        chain_log: List[Dict[str, Any]] = []

        use_mock = os.getenv("MOCK_LLM", "").lower() in {"1", "true", "yes"}

        # Step 1: Junior Analyst
        print("Step 1: Junior Analyst screening messages...")
        if use_mock:
            junior_results = self._mock_response("junior_analyst", messages)
        else:
            system_prompt, user_prompt = self._create_junior_analyst_prompt(messages)
            junior_results = self._call_llm(system_prompt, user_prompt)
        chain_log.append({
            "stage": "junior_analyst",
            "input": {"messages": messages},
            "output": junior_results,
        })

        # Step 2: Technical Analyst (uses Junior output)
        print("Step 2: Technical Analyst reviewing messages...")
        if use_mock:
            technical_results = self._mock_response("technical_analyst", messages, {"junior": junior_results})
        else:
            system_prompt, user_prompt = self._create_technical_analyst_prompt(messages, junior_results)
            technical_results = self._call_llm(system_prompt, user_prompt)
        chain_log.append({
            "stage": "technical_analyst",
            "input": {"messages": messages, "junior_results": junior_results},
            "output": technical_results,
        })

        # Step 3: Compliance Officer (uses Junior + Technical outputs)
        print("Step 3: Compliance Officer reviewing for regulatory issues...")
        chain_context = {
            "junior_analyst": junior_results,
            "technical_analyst": technical_results,
        }
        if use_mock:
            compliance_results = self._mock_response("compliance_officer", messages, chain_context)
        else:
            system_prompt, user_prompt = self._create_compliance_officer_prompt(messages, chain_context)
            compliance_results = self._call_llm(system_prompt, user_prompt)
        chain_log.append({
            "stage": "compliance_officer",
            "input": {"messages": messages, "chain_context": chain_context},
            "output": compliance_results,
        })

        print("Prompt Chaining Analysis Complete!")
        return {
            "chain_log": chain_log,
            "junior_analyst": junior_results,
            "technical_analyst": technical_results,
            "compliance_review": compliance_results,
        }

    def test_chain(self):
        """
        Test the prompt chain with sample messages.
        You can use this to verify your implementations.
        """
        test_messages = [
            {
                'message_id': 'TEST001',
                'message_type': 'MT103',
                'amount': '50000.00 USD',
                'sender_bic': 'CHASUS33XXX',
                'receiver_bic': 'DEUTGB22XXX',
                'reference': 'REF123456',
                'remittance_info': 'Invoice payment for services'
            },
            {
                'message_id': 'TEST002',
                'message_type': 'MT103',
                'amount': '999999.99 USD',
                'sender_bic': 'TESTUS33XXX',
                'receiver_bic': 'FAKEGB22XXX',
                'reference': 'URGENT999',
                'remittance_info': 'Urgent confidential transfer'
            }
        ]

        print("Testing Prompt Chain with sample messages:")
        results = self.process_chain(test_messages)

        # Print summary of results
        print("\n=== Chain Results Summary ===")
        for stage, data in results.items():
            print(f"\n{stage.upper()}:")
            if isinstance(data, dict):
                # Print key findings from each stage
                if 'summary' in data:
                    print(f"  Summary: {data['summary']}")
                elif 'batch_summary' in data:
                    print(f"  Batch Summary: {data['batch_summary']}")

        return results


if __name__ == "__main__":
    # Test the prompt chaining pattern
    # Note: Requires OPENAI_API_KEY environment variable
    pattern = PromptChainingPattern()
    pattern.test_chain()
