"""TEL, the Tesserae Expression Language."""

from tess_el._fill import fill, literal
from tess_el.analysis import Analysis, Diagnostic, Token, analyze
from tess_el.completion import Completion, Hover, completions, hover
from tess_el.condition import Condition, compile_condition, select, select_tracked
from tess_el.errors import (
    TelError,
    TelEvaluationError,
    TelLimitError,
    TelSyntaxError,
    TelVersionError,
)
from tess_el.expression import Expression, Tracked, compile_expression
from tess_el.language import LANGUAGE
from tess_el.limits import DEFAULT_LIMITS, Limits
from tess_el.origin import Origin
from tess_el.repeater import (
    Entry,
    Item,
    Reconciliation,
    Repeater,
    RepeaterState,
    compile_repeater,
    compile_repeater_parts,
)
from tess_el.scope import MapScope, Scope

__version__ = "0.2.0"

__all__ = [
    "Analysis",
    "Completion",
    "Condition",
    "DEFAULT_LIMITS",
    "Diagnostic",
    "LANGUAGE",
    "Entry",
    "Expression",
    "Hover",
    "Item",
    "Limits",
    "MapScope",
    "Origin",
    "Reconciliation",
    "Repeater",
    "RepeaterState",
    "Scope",
    "Token",
    "Tracked",
    "TelError",
    "TelEvaluationError",
    "TelLimitError",
    "TelSyntaxError",
    "TelVersionError",
    "__version__",
    "analyze",
    "compile_condition",
    "compile_expression",
    "compile_repeater",
    "compile_repeater_parts",
    "completions",
    "fill",
    "hover",
    "literal",
    "select",
    "select_tracked",
]
