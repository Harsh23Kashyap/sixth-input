export const METHOD_NAMES = {
  original: "Five supplied inputs",
  boundary: "Literal / boundaries",
  exhaustive: "Model-aware enumeration",
  random: "Model-aware random",
  cvc5: "cvc5 search",
  uniform: "Three uniform inputs",
  "random-20261129": "Random · sensitivity 20261129",
  "random-20261130": "Random · sensitivity 20261130",
};
export const PRIMARY_METHODS = [
  "original",
  "uniform",
  "boundary",
  "exhaustive",
  "random",
  "cvc5",
];
export const FAMILY_NAMES = {
  abs: "Absolute value",
  avg: "Mean of two",
  cal_sum: "Triangular sum",
  double_quadruple: "Double / quadruple",
  integer_square_root: "Integer square root",
  is_even: "Evenness",
  min_of_two: "Minimum of two",
  multi_return: "Two returns",
  quotient: "Quotient / remainder",
  return_seven: "Return seven",
  swap: "Swap",
  triple: "Triple",
};
export const KIND_NAMES = {
  always: "Unconditional change",
  first: "First supplied input",
  singleton: "Singleton change",
  interval: "Interval change",
  modular: "Modular change",
  coupled: "Coupled constraint",
  unchanged: "Unchanged output",
  impossible: "Impossible guard",
};

export function evaluateGuard(expr, args) {
  if (typeof expr === "boolean" || typeof expr === "number") return expr;
  const [op, ...items] = expr;
  if (op === "v") return args[items[0]];
  if (op === "and") return items.every((x) => evaluateGuard(x, args));
  if (op === "not") return !evaluateGuard(items[0], args);
  const a = evaluateGuard(items[0], args),
    b = evaluateGuard(items[1], args);
  switch (op) {
    case "eq":
      return a === b;
    case "ne":
      return a !== b;
    case "ge":
      return a >= b;
    case "le":
      return a <= b;
    case "add":
      return a + b;
    case "mul":
      return a * b;
    case "mod":
      return a - b * Math.floor(a / b);
    default:
      throw new Error(`Unsupported authored guard: ${op}`);
  }
}
export const formatArgs = (args) =>
  args.length === 1 ? String(args[0]) : `(${args.join(", ")})`;
export const formatOutputs = (values) =>
  values.length === 1
    ? String(values[0])
    : `(${values.map(String).join(", ")})`;
export const percent = (value) =>
  `${(value * 100).toFixed(2).replace(/\.00$/, "")}%`;
export function outcomeName(caught) {
  return caught === null
    ? "Unresolved execution"
    : caught
      ? "Counterexample found"
      : "No difference found";
}
export function toyOutput(input, trigger, equivalent) {
  return {
    reference: 3 * input,
    candidate: 3 * input + (!equivalent && input === trigger ? 1 : 0),
  };
}
export function findToyInput(trigger, equivalent) {
  for (let input = -32; input <= 32; input++) {
    const value = toyOutput(input, trigger, equivalent);
    if (value.reference !== value.candidate) return input;
  }
  return null;
}
