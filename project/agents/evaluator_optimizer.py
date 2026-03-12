"""
Evaluator-Optimizer Pattern for SWIFT Message Validation

This module implements iterative validation and correction of SWIFT messages.
The evaluator identifies issues, and the optimizer corrects them.
"""

from typing import Dict, List, Any, Tuple
from agents.workflow_agents.base_agents import SwiftCorrectionAgent
from config import Config
from models.swift_message import SWIFTMessage


def _validate_bic(bic: str) -> bool:
    """
    Validate a BIC (Bank Identifier Code) format.

    BIC format: 8 or 11 characters
    - 4 letters: Bank code
    - 2 letters: Country code
    - 2 letters/digits: Location code
    - 3 letters/digits: Branch code (optional)
    """
    if not bic:
        return False

    # BIC must be 8 or 11 characters
    if len(bic) not in [8, 11]:
        return False

    # First 4 characters must be letters (bank code)
    if not bic[:4].isalpha():
        return False

    # Characters 5-6 must be letters (country code)
    if not bic[4:6].isalpha():
        return False

    # Characters 7-8 must be alphanumeric (location code)
    if not bic[6:8].isalnum():
        return False

    # If 11 characters, last 3 must be alphanumeric (branch code)
    if len(bic) == 11 and not bic[8:11].isalnum():
        return False

    return True


def _evaluate_message(message: Dict, standards: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Evaluate a SWIFT message for compliance with standards."""
    errors = []

    # Check required fields
    for field in standards["required_fields"]:
        if field not in message or not message[field]:
            errors.append(f"Missing required field: {field}")

    # Validate message type
    if message.get("message_type") not in standards["valid_message_types"]:
        errors.append(f"Invalid message type: {message.get('message_type')}")

    # Validate reference length
    reference = message.get("reference", "")
    if len(reference) > standards["max_reference_length"]:
        errors.append(
            f"Reference too long: {len(reference)} chars (max {standards['max_reference_length']})"
        )

    # Validate amount
    try:
        amount_str = message.get("amount", "0")
        # Extract numeric value from amount string (e.g., "1000.00 USD" -> 1000.00)
        amount_value = float("".join(c for c in str(amount_str).split()[0] if c.isdigit() or c == "."))

        if amount_value > standards["max_amount"]:
            errors.append(f"Amount exceeds maximum: {amount_value}")
        elif amount_value < standards["min_amount"]:
            errors.append(f"Amount below minimum: {amount_value}")
    except (ValueError, IndexError, AttributeError):
        errors.append(f"Invalid amount format: {message.get('amount')}")

    # Validate BIC codes
    sender_bic = message.get("sender_bic", "")
    receiver_bic = message.get("receiver_bic", "")

    if not _validate_bic(sender_bic):
        errors.append(f"Invalid sender BIC: {sender_bic}")
    if not _validate_bic(receiver_bic):
        errors.append(f"Invalid receiver BIC: {receiver_bic}")

    # Check if same sender and receiver
    if sender_bic and sender_bic == receiver_bic:
        errors.append("Sender and receiver BIC cannot be the same")

    # Validate currency
    if "amount" in message:
        try:
            currency = str(message["amount"]).split()[-1]
            if currency not in standards["valid_currencies"]:
                errors.append(f"Invalid currency: {currency}")
        except (IndexError, AttributeError):
            errors.append("Cannot extract currency from amount")

    is_valid = len(errors) == 0
    return is_valid, errors


class SwiftEvaluatorAgent:
    """Evaluator agent that checks SWIFT message validity."""

    def __init__(self, standards: Dict[str, Any]):
        self.standards = standards

    def evaluate(self, message: Dict) -> Tuple[bool, List[str]]:
        return _evaluate_message(message, self.standards)


class SwiftOptimizerAgent:
    """Optimizer agent that corrects SWIFT messages based on errors."""

    def __init__(self):
        self.correction_agent = SwiftCorrectionAgent()

    def optimize(self, message: Dict, errors: List[str]) -> Dict:
        return self.correction_agent.respond(message, errors)


class EvaluatorOptimizerAgent:
    """
    Evaluator-Optimizer agent that orchestrates evaluation and correction.

    Required rubric behavior:
    - Calls evaluator_agent to assess validity.
    - Passes invalid messages to optimizer_agent for correction.
    - Returns a valid SWIFTMessage object.
    """

    def __init__(
        self,
        evaluator_agent: SwiftEvaluatorAgent = None,
        optimizer_agent: SwiftOptimizerAgent = None,
        max_iterations: int = 3,
        standards: Dict[str, Any] = None,
    ):
        self.config = Config()
        self.standards = standards or {
            "max_reference_length": 16,
            "max_amount": 999999999.99,
            "min_amount": 0.01,
            "required_fields": [
                "message_type",
                "reference",
                "amount",
                "sender_bic",
                "receiver_bic",
            ],
            "valid_message_types": ["MT103", "MT202"],
            "valid_currencies": ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "SGD", "HKD"],
        }
        self.evaluator_agent = evaluator_agent or SwiftEvaluatorAgent(self.standards)
        self.optimizer_agent = optimizer_agent or SwiftOptimizerAgent()
        self.max_iterations = max_iterations

    def process(self, message: Dict) -> SWIFTMessage:
        """Evaluate and optimize a single message, returning a SWIFTMessage."""
        working = message.model_dump() if isinstance(message, SWIFTMessage) else dict(message)
        last_errors: List[str] = []
        is_valid = False

        for _ in range(self.max_iterations):
            is_valid, last_errors = self.evaluator_agent.evaluate(working)
            if is_valid:
                break
            working = self.optimizer_agent.optimize(working, last_errors)

        working["validation_status"] = "VALID" if is_valid else "INVALID"
        working["validation_errors"] = [] if is_valid else last_errors
        return self._to_swift_message(working)

    def _to_swift_message(self, data: Dict) -> SWIFTMessage:
        """Normalize a dict into a SWIFTMessage object."""
        normalized = dict(data)

        # Split amount into amount/currency if needed
        amount_str = str(normalized.get("amount", ""))
        if amount_str and not normalized.get("currency"):
            parts = amount_str.split()
            if len(parts) >= 2:
                normalized["amount"] = parts[0]
                normalized["currency"] = parts[1]

        # Ensure required fields for SWIFTMessage
        normalized["message_type"] = normalized.get("message_type") or "MT103"
        normalized["reference"] = normalized.get("reference") or "UNKNOWN"
        normalized["amount"] = normalized.get("amount") or "0.00"
        normalized["currency"] = normalized.get("currency") or "USD"
        normalized["sender_bic"] = normalized.get("sender_bic") or "UNKNUS00"
        normalized["receiver_bic"] = normalized.get("receiver_bic") or "UNKNGB00"
        normalized["value_date"] = normalized.get("value_date") or "000000"

        return SWIFTMessage(**normalized)


class EvaluatorOptimizerPattern:
    """
    Implements the evaluator-optimizer pattern for SWIFT message processing.

    This pattern:
    1. Evaluates messages for compliance with SWIFT standards
    2. Optimizes (corrects) any identified issues
    3. Re-evaluates to ensure corrections are valid
    4. Repeats up to MAX_ITERATIONS times
    """

    def __init__(self):
        """Initialize the evaluator-optimizer pattern."""
        self.config = Config()
        self.MAX_ITERATIONS = 3
        self.correction_agent = SwiftCorrectionAgent()

        # SWIFT validation rules
        self.SWIFT_STANDARDS = {
            "max_reference_length": 16,
            "max_amount": 999999999.99,
            "min_amount": 0.01,
            "required_fields": [
                "message_type", "reference", "amount",
                "sender_bic", "receiver_bic"
            ],
            "valid_message_types": ["MT103", "MT202"],
            "valid_currencies": ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "SGD", "HKD"]
        }

    def evaluate_message(self, message: Dict) -> Tuple[bool, List[str]]:
        """
        Evaluate a SWIFT message for compliance with standards.

        Args:
            message: SWIFT message to evaluate

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check required fields
        for field in self.SWIFT_STANDARDS["required_fields"]:
            if field not in message or not message[field]:
                errors.append(f"Missing required field: {field}")

        # Validate message type
        if message.get("message_type") not in self.SWIFT_STANDARDS["valid_message_types"]:
            errors.append(f"Invalid message type: {message.get('message_type')}")

        # Validate reference length
        reference = message.get("reference", "")
        if len(reference) > self.SWIFT_STANDARDS["max_reference_length"]:
            errors.append(f"Reference too long: {len(reference)} chars (max {self.SWIFT_STANDARDS['max_reference_length']})")

        # Validate amount
        try:
            amount_str = message.get("amount", "0")
            # Extract numeric value from amount string (e.g., "1000.00 USD" -> 1000.00)
            amount_value = float(''.join(c for c in amount_str.split()[0] if c.isdigit() or c == '.'))

            if amount_value > self.SWIFT_STANDARDS["max_amount"]:
                errors.append(f"Amount exceeds maximum: {amount_value}")
            elif amount_value < self.SWIFT_STANDARDS["min_amount"]:
                errors.append(f"Amount below minimum: {amount_value}")
        except (ValueError, IndexError, AttributeError):
            errors.append(f"Invalid amount format: {message.get('amount')}")

        # Validate BIC codes
        sender_bic = message.get("sender_bic", "")
        receiver_bic = message.get("receiver_bic", "")

        if not self._validate_bic(sender_bic):
            errors.append(f"Invalid sender BIC: {sender_bic}")
        if not self._validate_bic(receiver_bic):
            errors.append(f"Invalid receiver BIC: {receiver_bic}")

        # Check if same sender and receiver
        if sender_bic and sender_bic == receiver_bic:
            errors.append("Sender and receiver BIC cannot be the same")

        # Validate currency
        if "amount" in message:
            try:
                currency = message["amount"].split()[-1]
                if currency not in self.SWIFT_STANDARDS["valid_currencies"]:
                    errors.append(f"Invalid currency: {currency}")
            except (IndexError, AttributeError):
                errors.append("Cannot extract currency from amount")

        is_valid = len(errors) == 0
        return is_valid, errors

    def _validate_bic(self, bic: str) -> bool:
        """
        Validate a BIC (Bank Identifier Code) format.

        BIC format: 8 or 11 characters
        - 4 letters: Bank code
        - 2 letters: Country code
        - 2 letters/digits: Location code
        - 3 letters/digits: Branch code (optional)

        Args:
            bic: BIC code to validate

        Returns:
            True if valid, False otherwise
        """
        if not bic:
            return False

        # BIC must be 8 or 11 characters
        if len(bic) not in [8, 11]:
            return False

        # First 4 characters must be letters (bank code)
        if not bic[:4].isalpha():
            return False

        # Characters 5-6 must be letters (country code)
        if not bic[4:6].isalpha():
            return False

        # Characters 7-8 must be alphanumeric (location code)
        if not bic[6:8].isalnum():
            return False

        # If 11 characters, last 3 must be alphanumeric (branch code)
        if len(bic) == 11 and not bic[8:11].isalnum():
            return False

        return True

    def optimize_message(self, message: Dict, errors: List[str]) -> Dict:
        """
        Optimize (correct) a SWIFT message based on identified errors.

        NOTE: This method uses the SwiftCorrectionAgent that You implement
        in base_agents.py (TODOs 7-9).

        Args:
            message: SWIFT message to optimize
            errors: List of errors to correct

        Returns:
            Optimized message
        """
        if not errors:
            return message

        try:
            # Use the correction agent to fix errors
            corrected = self.correction_agent.respond(message, errors)

            # Ensure all required fields are present in the corrected message
            for field in self.SWIFT_STANDARDS["required_fields"]:
                if field not in corrected:
                    corrected[field] = message.get(field, "")

            return corrected

        except Exception as e:
            print(f"Error during optimization: {e}")
            return message

    def process_with_evaluator_optimizer(self, messages: List[Dict]) -> List[Dict]:
        """
        Process messages through the evaluator-optimizer pattern.

        Args:
            messages: List of SWIFT messages to process

        Returns:
            List of validated and optimized messages
        """
        print("=" * 60)
        print("EVALUATOR-OPTIMIZER PATTERN PROCESSING")
        print("=" * 60)

        optimized_messages = []

        for i, message in enumerate(messages):
            print(f"\nProcessing message {i+1}/{len(messages)}: {message.get('message_id', 'Unknown')}")

            # Iterative evaluation and optimization
            for iteration in range(self.MAX_ITERATIONS):
                is_valid, errors = self.evaluate_message(message)

                if is_valid:
                    print(f"  ✓ Message valid after {iteration} iteration(s)")
                    message['validation_status'] = 'VALID'
                    message['validation_errors'] = []
                    break
                else:
                    print(f"  Iteration {iteration + 1}: Found {len(errors)} error(s)")
                    for error in errors[:3]:  # Show first 3 errors
                        print(f"    - {error}")

                    if iteration < self.MAX_ITERATIONS - 1:
                        # Attempt to optimize
                        print(f"  Attempting optimization...")
                        message = self.optimize_message(message, errors)
                    else:
                        # Max iterations reached
                        print(f"  ✗ Max iterations reached. Message still has errors.")
                        message['validation_status'] = 'INVALID'
                        message['validation_errors'] = errors

            optimized_messages.append(message)

        # Print summary
        valid_count = sum(1 for m in optimized_messages if m.get('validation_status') == 'VALID')
        print(f"\n{'=' * 60}")
        print(f"EVALUATOR-OPTIMIZER SUMMARY")
        print(f"{'=' * 60}")
        print(f"Total messages processed: {len(optimized_messages)}")
        print(f"Valid messages: {valid_count}")
        print(f"Invalid messages: {len(optimized_messages) - valid_count}")

        return optimized_messages

    def test_pattern(self):
        """
        Test the evaluator-optimizer pattern with sample messages.
        You can use this to verify the pattern works with your implementations.
        """
        test_messages = [
            {
                'message_id': 'VALID001',
                'message_type': 'MT103',
                'reference': 'REF123456',
                'amount': '5000.00 USD',
                'sender_bic': 'CHASUS33XXX',
                'receiver_bic': 'DEUTDEFFXXX',
                'remittance_info': 'Invoice payment'
            },
            {
                'message_id': 'INVALID001',
                'message_type': 'MT999',  # Invalid type
                'reference': 'THIS_REFERENCE_IS_WAY_TOO_LONG_12345',  # Too long
                'amount': '9999999999.99 USD',  # Too large
                'sender_bic': 'INVALID',  # Invalid BIC
                'receiver_bic': 'INVALID',  # Invalid BIC
                'remittance_info': 'Test invalid message'
            },
            {
                'message_id': 'FIXABLE001',
                'message_type': 'MT103',
                'reference': 'REF_NEEDS_FIX_123456789',  # Slightly too long
                'amount': '0.001 USD',  # Too small
                'sender_bic': 'TEST1234',  # Invalid format
                'receiver_bic': 'BARCGB22XXX',
                'remittance_info': 'Should be fixable'
            }
        ]

        print("Testing Evaluator-Optimizer Pattern\n")
        results = self.process_with_evaluator_optimizer(test_messages)

        print("\nTest Results:")
        for msg in results:
            print(f"\n{msg.get('message_id')}:")
            print(f"  Status: {msg.get('validation_status')}")
            if msg.get('validation_errors'):
                print(f"  Remaining errors: {len(msg.get('validation_errors'))}")

        return results


if __name__ == "__main__":
    # Test the evaluator-optimizer pattern
    pattern = EvaluatorOptimizerPattern()
    pattern.test_pattern()
