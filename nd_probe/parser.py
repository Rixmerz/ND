"""
nd-probe: AST parsing and pattern extraction.
"""

import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple


@dataclass
class ShapeInfo:
    """Detected tensor shape."""
    file: str
    line: int
    shape: Optional[List[int]]  # None if dynamic
    shape_source: str  # "literal", "variable", "dynamic"
    variable_name: Optional[str] = None


@dataclass
class LoopInfo:
    """Detected loop structure."""
    file: str
    line: int
    variable: str
    bound: Optional[int]  # None if dynamic
    depth: int  # nesting level
    parent_vars: List[str] = field(default_factory=list)


@dataclass
class AccessInfo:
    """Detected tensor access pattern."""
    file: str
    line: int
    tensor_name: str
    indices: List[str]  # index expressions as strings
    access_type: str  # SEQUENTIAL, STRIDED, SLICE, RANDOM, DESTRUCTIVE
    in_loop: bool
    loop_vars: List[str] = field(default_factory=list)
    estimated_accesses: Optional[int] = None


class ShapeExtractor(ast.NodeVisitor):
    """Extract tensor shapes from AST."""

    SHAPE_FUNCTIONS = {
        # NumPy
        ("np", "zeros"), ("np", "ones"), ("np", "empty"),
        ("np", "ndarray"), ("numpy", "zeros"), ("numpy", "ones"),
        ("numpy", "empty"), ("numpy", "ndarray"),
        # PyTorch
        ("torch", "zeros"), ("torch", "ones"), ("torch", "empty"),
        ("torch", "tensor"), ("torch", "randn"), ("torch", "rand"),
    }

    def __init__(self, filename: str):
        self.filename = filename
        self.shapes: List[ShapeInfo] = []
        self.assignments: Dict[str, Any] = {}  # variable -> value

    def visit_Assign(self, node: ast.Assign):
        """Track simple assignments for shape resolution."""
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
            value = self._try_eval_const(node.value)
            if value is not None:
                self.assignments[var_name] = value
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call):
        """Detect tensor creation calls."""
        func_info = self._get_func_info(node.func)

        if func_info in self.SHAPE_FUNCTIONS:
            shape = self._extract_shape_from_call(node)
            if shape is not None:
                self.shapes.append(shape)

        # Check for reshape calls
        if isinstance(node.func, ast.Attribute):
            if node.func.attr in ("reshape", "view"):
                shape = self._extract_shape_from_args(node.args, node.lineno)
                if shape:
                    self.shapes.append(shape)

        self.generic_visit(node)

    def _get_func_info(self, func_node) -> Optional[Tuple[str, str]]:
        """Get (module, function) tuple from call."""
        if isinstance(func_node, ast.Attribute):
            if isinstance(func_node.value, ast.Name):
                return (func_node.value.id, func_node.attr)
        return None

    def _extract_shape_from_call(self, node: ast.Call) -> Optional[ShapeInfo]:
        """Extract shape from tensor creation call."""
        if not node.args:
            return None
        return self._extract_shape_from_args(node.args, node.lineno)

    def _extract_shape_from_args(self, args: List, lineno: int) -> Optional[ShapeInfo]:
        """Extract shape from function arguments."""
        if not args:
            return None

        first_arg = args[0]

        # Tuple literal: np.zeros((2, 3, 6))
        if isinstance(first_arg, ast.Tuple):
            shape = self._try_eval_tuple(first_arg)
            if shape and all(isinstance(x, int) for x in shape):
                return ShapeInfo(
                    file=self.filename,
                    line=lineno,
                    shape=list(shape),
                    shape_source="literal"
                )
            return ShapeInfo(
                file=self.filename,
                line=lineno,
                shape=None,
                shape_source="dynamic"
            )

        # List literal: np.zeros([2, 3, 6])
        if isinstance(first_arg, ast.List):
            shape = self._try_eval_list(first_arg)
            if shape and all(isinstance(x, int) for x in shape):
                return ShapeInfo(
                    file=self.filename,
                    line=lineno,
                    shape=list(shape),
                    shape_source="literal"
                )
            return ShapeInfo(
                file=self.filename,
                line=lineno,
                shape=None,
                shape_source="dynamic"
            )

        # Variable reference: np.zeros(shape)
        if isinstance(first_arg, ast.Name):
            var_name = first_arg.id
            if var_name in self.assignments:
                value = self.assignments[var_name]
                if isinstance(value, (list, tuple)) and all(isinstance(x, int) for x in value):
                    return ShapeInfo(
                        file=self.filename,
                        line=lineno,
                        shape=list(value),
                        shape_source="variable",
                        variable_name=var_name
                    )
            return ShapeInfo(
                file=self.filename,
                line=lineno,
                shape=None,
                shape_source="dynamic",
                variable_name=var_name
            )

        # Multiple positional args: np.zeros(2, 3, 6)
        if len(args) > 1:
            shape = []
            for arg in args:
                val = self._try_eval_const(arg)
                if isinstance(val, int):
                    shape.append(val)
                else:
                    return ShapeInfo(
                        file=self.filename,
                        line=lineno,
                        shape=None,
                        shape_source="dynamic"
                    )
            if shape:
                return ShapeInfo(
                    file=self.filename,
                    line=lineno,
                    shape=shape,
                    shape_source="literal"
                )

        return None

    def _try_eval_const(self, node) -> Any:
        """Try to evaluate a node as a constant."""
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Num):  # Python 3.7 compat
            return node.n
        if isinstance(node, ast.Name):
            return self.assignments.get(node.id)
        if isinstance(node, ast.Tuple):
            return self._try_eval_tuple(node)
        if isinstance(node, ast.List):
            return self._try_eval_list(node)
        return None

    def _try_eval_tuple(self, node: ast.Tuple) -> Optional[tuple]:
        """Try to evaluate tuple elements."""
        values = []
        for elt in node.elts:
            val = self._try_eval_const(elt)
            if val is None:
                return None
            values.append(val)
        return tuple(values)

    def _try_eval_list(self, node: ast.List) -> Optional[list]:
        """Try to evaluate list elements."""
        values = []
        for elt in node.elts:
            val = self._try_eval_const(elt)
            if val is None:
                return None
            values.append(val)
        return values


class LoopExtractor(ast.NodeVisitor):
    """Extract loop structures from AST."""

    def __init__(self, filename: str):
        self.filename = filename
        self.loops: List[LoopInfo] = []
        self._loop_stack: List[str] = []

    def visit_For(self, node: ast.For):
        """Detect for loops with range."""
        var_name = None
        if isinstance(node.target, ast.Name):
            var_name = node.target.id
        elif isinstance(node.target, ast.Tuple):
            # for i, j in ... - take first
            if node.target.elts and isinstance(node.target.elts[0], ast.Name):
                var_name = node.target.elts[0].id

        bound = self._extract_range_bound(node.iter)

        if var_name:
            loop_info = LoopInfo(
                file=self.filename,
                line=node.lineno,
                variable=var_name,
                bound=bound,
                depth=len(self._loop_stack) + 1,
                parent_vars=list(self._loop_stack)
            )
            self.loops.append(loop_info)
            self._loop_stack.append(var_name)

        self.generic_visit(node)

        if var_name:
            self._loop_stack.pop()

    def _extract_range_bound(self, iter_node) -> Optional[int]:
        """Extract bound from range() call."""
        if not isinstance(iter_node, ast.Call):
            return None

        func = iter_node.func
        if not (isinstance(func, ast.Name) and func.id == "range"):
            return None

        args = iter_node.args
        if not args:
            return None

        # range(n) -> bound is n
        # range(0, n) -> bound is n
        if len(args) == 1:
            return self._try_eval_int(args[0])
        elif len(args) >= 2:
            return self._try_eval_int(args[1])

        return None

    def _try_eval_int(self, node) -> Optional[int]:
        """Try to evaluate node as integer."""
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.Num):  # Python 3.7 compat
            return node.n
        return None


class AccessExtractor(ast.NodeVisitor):
    """Extract tensor access patterns from AST."""

    def __init__(self, filename: str, loop_vars: List[str]):
        self.filename = filename
        self.loop_vars = set(loop_vars)
        self.accesses: List[AccessInfo] = []
        self._current_loop_vars: List[str] = []
        self._in_loop = False

    def visit_For(self, node: ast.For):
        """Track loop context."""
        var_name = None
        if isinstance(node.target, ast.Name):
            var_name = node.target.id

        was_in_loop = self._in_loop
        self._in_loop = True
        if var_name:
            self._current_loop_vars.append(var_name)

        self.generic_visit(node)

        if var_name:
            self._current_loop_vars.pop()
        self._in_loop = was_in_loop

    def visit_Subscript(self, node: ast.Subscript):
        """Detect tensor subscript access."""
        tensor_name = self._get_tensor_name(node.value)
        if tensor_name:
            indices, access_type = self._analyze_slice(node.slice)
            self.accesses.append(AccessInfo(
                file=self.filename,
                line=node.lineno,
                tensor_name=tensor_name,
                indices=indices,
                access_type=access_type,
                in_loop=self._in_loop,
                loop_vars=list(self._current_loop_vars)
            ))
        self.generic_visit(node)

    def _get_tensor_name(self, node) -> Optional[str]:
        """Get tensor variable name."""
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Subscript):
            return self._get_tensor_name(node.value)
        return None

    def _analyze_slice(self, slice_node) -> Tuple[List[str], str]:
        """Analyze slice/index to determine access type."""
        indices = []
        has_slice = False
        has_loop_var = False
        has_random = False
        is_destructive = False

        # Handle different slice types
        if isinstance(slice_node, ast.Tuple):
            elements = slice_node.elts
        else:
            elements = [slice_node]

        for elt in elements:
            idx_str, idx_type = self._analyze_index(elt)
            indices.append(idx_str)

            if idx_type == "slice":
                has_slice = True
            elif idx_type == "loop_var":
                has_loop_var = True
            elif idx_type == "random":
                has_random = True
            elif idx_type == "destructive":
                is_destructive = True

        # Determine overall access type
        if is_destructive:
            access_type = "DESTRUCTIVE"
        elif has_random:
            access_type = "RANDOM"
        elif has_slice and has_loop_var:
            access_type = "SLICE"
        elif has_slice:
            access_type = "SLICE"
        elif has_loop_var:
            access_type = "SEQUENTIAL"
        else:
            access_type = "RANDOM"

        return indices, access_type

    def _analyze_index(self, node) -> Tuple[str, str]:
        """Analyze single index expression."""
        # Slice: T[:]
        if isinstance(node, ast.Slice):
            return ":", "slice"

        # Name: T[i]
        if isinstance(node, ast.Name):
            if node.id in self.loop_vars or node.id in self._current_loop_vars:
                return node.id, "loop_var"
            return node.id, "random"

        # Constant: T[0]
        if isinstance(node, ast.Constant):
            return str(node.value), "constant"
        if isinstance(node, ast.Num):
            return str(node.n), "constant"

        # Boolean array / fancy indexing
        if isinstance(node, ast.Subscript):
            return ast.unparse(node) if hasattr(ast, 'unparse') else "expr", "destructive"

        # BinOp: T[i+1]
        if isinstance(node, ast.BinOp):
            # Check if involves loop variable
            names = self._extract_names(node)
            if names & (self.loop_vars | set(self._current_loop_vars)):
                return ast.unparse(node) if hasattr(ast, 'unparse') else "expr", "loop_var"
            return ast.unparse(node) if hasattr(ast, 'unparse') else "expr", "random"

        return "?", "random"

    def _extract_names(self, node) -> set:
        """Extract all Name nodes from expression."""
        names = set()
        for child in ast.walk(node):
            if isinstance(child, ast.Name):
                names.add(child.id)
        return names


def parse_file(filepath: Path) -> Tuple[List[ShapeInfo], List[LoopInfo], List[AccessInfo], int]:
    """
    Parse a Python file and extract shapes, loops, and accesses.
    Returns (shapes, loops, accesses, line_count).
    """
    try:
        source = filepath.read_text(encoding='utf-8')
        tree = ast.parse(source)
    except (SyntaxError, UnicodeDecodeError):
        return [], [], [], 0

    filename = str(filepath)
    line_count = len(source.splitlines())

    # Extract shapes
    shape_extractor = ShapeExtractor(filename)
    shape_extractor.visit(tree)

    # Extract loops
    loop_extractor = LoopExtractor(filename)
    loop_extractor.visit(tree)

    # Extract accesses (with loop var context)
    loop_vars = [loop.variable for loop in loop_extractor.loops]
    access_extractor = AccessExtractor(filename, loop_vars)
    access_extractor.visit(tree)

    return (
        shape_extractor.shapes,
        loop_extractor.loops,
        access_extractor.accesses,
        line_count
    )
