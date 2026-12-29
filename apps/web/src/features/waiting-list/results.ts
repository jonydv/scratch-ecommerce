export const RESULT_PARAM = "lista";
export const RESULT = { done: "anotado", failed: "error" } as const;

export const WAITING_LIST_RESULTS = {
  done: `/?${RESULT_PARAM}=${RESULT.done}`,
  failed: `/?${RESULT_PARAM}=${RESULT.failed}`,
} as const;
