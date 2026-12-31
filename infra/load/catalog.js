// 50 visitors browsing the catalogue. docs/plan/12-testing-and-deployment.md: 95 % of the
// answers in under 500 ms. No purchases: they would load the payment provider's sandbox.
import { check, sleep } from "k6";
import http from "k6/http";

const BASE = __ENV.BASE_URL || "http://host.docker.internal:3000";
const PRODUCTS = ["zapatilla-de-ejemplo", "remera-de-ejemplo", "taza-de-ejemplo"];

export const options = {
  vus: Number(__ENV.VISITORS || 50),
  duration: __ENV.DURATION || "3m",
  thresholds: {
    http_req_duration: ["p(95)<500"],
    http_req_failed: ["rate<0.01"],
  },
};

function visit(path) {
  const response = http.get(`${BASE}${path}`, { tags: { name: path.split("?")[0] } });
  check(response, { "answers 200": (r) => r.status === 200 });
  // Someone reading before the next click.
  sleep(1 + Math.random() * 3);
}

export default function () {
  visit("/");
  visit("/productos");
  visit(`/productos/${PRODUCTS[Math.floor(Math.random() * PRODUCTS.length)]}`);
  visit("/productos?q=ejemplo");
}
