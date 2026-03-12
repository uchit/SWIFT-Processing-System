"""
SWIFT Transaction Processing System with Agent Patterns
Main application entry point

This is the main integration point where all agent patterns work together
to process SWIFT messages through a complete pipeline.
"""

from typing import List, Dict
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import Config
from models.swift_message import SWIFTMessage
from services.swift_generator import SWIFTGenerator

# Import the agent patterns you'll be using
from agents.evaluator_optimizer import EvaluatorOptimizerPattern
from agents.parallelization import ParallelizationPattern
from agents.orchestrator_worker import OrchestratorWorkerPattern
from agents.prompt_chaining import PromptChainingPattern


class SWIFTProcessingSystem:
    """Main system orchestrating all agent patterns for SWIFT processing"""

    def __init__(self):
        self.config = Config()
        self.swift_generator = SWIFTGenerator()

        # Initialize agent patterns
        # NOTE: These classes are scaffolded in the agents folder
        # You'll need to complete the TODOs in each file for them to work properly
        self.evaluator_optimizer = EvaluatorOptimizerPattern()
        self.parallelization_agent = ParallelizationPattern()
        self.orchestrator_worker = OrchestratorWorkerPattern()
        self.prompt_chaining_agent = PromptChainingPattern()
    
    def generate_swift_messages(self) -> List[Dict]:
        """Generate SWIFT messages for testing"""
        messages = self.swift_generator.generate_messages(
            count=self.config.MESSAGE_COUNT,
            bank_count=self.config.BANK_COUNT
        )
        # Normalize to dicts and include currency with amount for validation
        normalized = []
        for msg in messages:
            if isinstance(msg, SWIFTMessage):
                data = msg.model_dump()
                amount = data.get("amount", "")
                currency = data.get("currency", "")
                if currency and currency not in amount:
                    data["amount"] = f"{amount} {currency}"
                normalized.append(data)
            else:
                normalized.append(msg)
        return normalized
    
    def process_with_evaluator_optimizer(self, messages: List[Dict]) -> List[Dict]:
        """
        Step 1: Validate and correct SWIFT messages using Evaluator-Optimizer pattern

        This method calls the evaluator optimizer pattern to validate and fix messages.
        """
        print("\n" + "=" * 60)
        print("STEP 1: EVALUATOR-OPTIMIZER PATTERN")
        print("=" * 60)

        # Call the evaluator optimizer's process method
        validated_messages = self.evaluator_optimizer.process_with_evaluator_optimizer(messages)
        return validated_messages

    def process_with_parallelization(self, messages: List[Dict]) -> List[Dict]:
        """
        Step 2: Process messages in parallel with fraud detection

        This method uses parallel processing to run multiple fraud detection agents.
        """
        print("\n" + "=" * 60)
        print("STEP 2: PARALLELIZATION PATTERN")
        print("=" * 60)

        # Process messages in parallel using fraud detection agents
        processed_messages = self.parallelization_agent.process_batch_parallel(messages)
        return processed_messages

    def process_with_prompt_chaining(self, messages: List[Dict]) -> Dict:
        """
        Step 3: Enhanced fraud analysis using Prompt Chaining pattern

        This method chains multiple AI agents for comprehensive fraud analysis.
        """
        print("\n" + "=" * 60)
        print("STEP 3: PROMPT CHAINING PATTERN")
        print("=" * 60)

        # Process through the chain of agents
        chain_results = self.prompt_chaining_agent.process_chain(messages)
        return chain_results

    def process_with_orchestrator_worker(self, messages: List[Dict]) -> None:
        """
        Step 4: Process transactions using Orchestrator-Worker pattern

        This method uses an orchestrator to create tasks and workers to execute them.
        """
        print("\n" + "=" * 60)
        print("STEP 4: ORCHESTRATOR-WORKER PATTERN")
        print("=" * 60)

        # TODO 5: Modify clean messages logic (5 points)
        # INSTRUCTIONS:
        # Currently, this filters for non-fraudulent messages only.
        # You need to create TWO different sets of reports:
        #
        # Set 1: Run with non-fraudulent messages (current implementation)
        # Set 2: Modify this to create a different report set. Options:
        #   - Filter for only fraudulent messages
        #   - Filter for high-value transactions (amount > 50000)
        #   - Filter for specific message types (MT103 only or MT202 only)
        #   - Filter for specific currencies
        #   - Create a mixed set with different criteria
        #
        # EXAMPLE MODIFICATIONS:
        # Option 1 - Only fraudulent messages:
        # clean_messages = [msg for msg in messages if msg.get('fraud_status') == "FRAUDULENT"]
        #
        # Option 2 - High value transactions:
        # clean_messages = []
        # for msg in messages:
        #     try:
        #         amount = float(msg.get('amount', '0').split()[0])
        #         if amount > 50000:
        #             clean_messages.append(msg)
        #     except:
        #         pass
        #
        # Option 3 - Specific message type:
        # clean_messages = [msg for msg in messages if msg.get('message_type') == 'MT103']

        # Report 1: Non-fraudulent messages
        clean_messages = [msg for msg in messages if msg.get('fraud_status') != "FRAUDULENT"]
        clean_report = self.orchestrator_worker.process_with_orchestrator(clean_messages)
        with open("reports/clean_report.json", "w") as f:
            json.dump(clean_report, f, indent=2, default=str)

        # Report 2: High value transactions
        high_value_messages = []
        for msg in messages:
            try:
                amount_str = str(msg.get('amount', '0')).split()[0]
                amount_val = float(''.join(c for c in amount_str if c.isdigit() or c == '.'))
                if amount_val > 50000:
                    high_value_messages.append(msg)
            except Exception:
                continue

        if high_value_messages:
            print("\nRunning orchestrator on high-value transactions...")
            high_value_report = self.orchestrator_worker.process_with_orchestrator(high_value_messages)
            with open("reports/high_value_report.json", "w") as f:
                json.dump(high_value_report, f, indent=2, default=str)
        else:
            print("No high-value transactions found for report 2.")

        # Report 3: USD-only messages (distinct grouping)
        usd_messages = [m for m in messages if str(m.get("amount", "")).endswith(" USD") or m.get("currency") == "USD"]
        if usd_messages:
            print("\nRunning orchestrator on USD-only transactions...")
            usd_report = self.orchestrator_worker.process_with_orchestrator(usd_messages)
            with open("reports/usd_report.json", "w") as f:
                json.dump(usd_report, f, indent=2, default=str)
        else:
            print("No USD transactions found for report 3.")
        
    
    def run(self):
        """Main execution method - Orchestrates all agent patterns in sequence"""
        try:
            print("=" * 60)
            print("SWIFT TRANSACTION PROCESSING SYSTEM")
            print("=" * 60)

            # Step 1: Generate SWIFT messages
            print("\nGenerating SWIFT messages...")
            messages = self.generate_swift_messages()
            print(f"Generated {len(messages)} SWIFT messages")

            # Ensure reports directory exists
            import os
            os.makedirs("reports", exist_ok=True)

            # TODO 1: Call evaluator optimizer (5 points)
            # INSTRUCTIONS:
            # Call the process_with_evaluator_optimizer method and store the result
            # The method takes the messages list as input and returns validated messages
            #
            # EXAMPLE:
            # validated_messages = self.process_with_evaluator_optimizer(messages)
            #
            # YOUR CODE HERE (remove the pass statement):
            validated_messages = self.process_with_evaluator_optimizer(messages)

            # TODO 2: Call parallelization process (5 points)
            # INSTRUCTIONS:
            # Call process_with_parallelization with the results from TODO 1
            # This will run fraud detection agents in parallel
            #
            # EXAMPLE:
            # processed_messages = self.process_with_parallelization(validated_messages)
            #
            # YOUR CODE HERE (remove the pass statement):
            processed_messages = self.process_with_parallelization(validated_messages)

            # TODO 3: Call prompt chaining (5 points)
            # INSTRUCTIONS:
            # Call process_with_prompt_chaining with the results from TODO 2
            # This will run the chain of specialized fraud analysis agents
            #
            # EXAMPLE:
            # chain_results = self.process_with_prompt_chaining(processed_messages)
            #
            # YOUR CODE HERE (remove the pass statement):
            chain_results = self.process_with_prompt_chaining(processed_messages)

            # TODO 4: Pass results to orchestrator (5 points)
            # INSTRUCTIONS:
            # Call process_with_orchestrator_worker with the messages from TODO 2
            # (We use processed_messages, not chain_results, as the orchestrator needs the messages)
            #
            # EXAMPLE:
            # self.process_with_orchestrator_worker(processed_messages)
            #
            # YOUR CODE HERE (remove the pass statement):
            self.process_with_orchestrator_worker(processed_messages)

            print("\n" + "=" * 60)
            print("PROCESSING COMPLETE")
            print("=" * 60)

        except Exception as e:
            print(f"Error in main execution: {e}")
            raise


if __name__ == "__main__":
    system = SWIFTProcessingSystem()
    system.run()
