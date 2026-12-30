from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import hashlib


PRODUCTS = [
    ("PRD-1001", "Wireless Headphones", 89.90),
    ("PRD-1002", "Smart Watch", 149.00),
    ("PRD-1003", "Laptop Stand", 39.90),
    ("PRD-1004", "Mechanical Keyboard", 109.00),
    ("PRD-1005", "Gaming Mouse", 59.90),
    ("PRD-1006", "USB-C Hub", 44.50),
    ("PRD-1007", "Portable SSD", 119.00),
    ("PRD-1008", "Bluetooth Speaker", 79.00),
    ("PRD-1009", "Webcam HD", 69.90),
    ("PRD-1010", "Monitor 27 inch", 229.00),
]

COUNTRIES = [
    ("TN", "TND", 0.28), ("FR", "EUR", 0.19), ("DE", "EUR", 0.14),
    ("IT", "EUR", 0.10), ("ES", "EUR", 0.09), ("GB", "EUR", 0.08),
    ("MA", "TND", 0.06), ("US", "EUR", 0.06),
]

SERVICES = [
    "web-frontend", "api-gateway", "auth-service", "catalog-service",
    "search-service", "cart-service", "inventory-service", "order-service",
    "payment-service", "notification-service", "shipping-service",
    "refund-service", "fraud-service", "database", "redis-cache",
    "message-broker",
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) Safari/18.0",
    "Mozilla/5.0 (X11; Linux x86_64) Firefox/133.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1) Mobile Safari/604.1",
    "Mozilla/5.0 (Linux; Android 15) Chrome/131.0 Mobile",
]
BOT_AGENTS = [
    "Googlebot/2.1 (+http://www.google.com/bot.html)",
    "Bingbot/2.0 (+http://www.bing.com/bingbot.htm)",
    "python-requests/2.32",
    "HeadlessChrome/131.0",
    "Scrapy/2.12",
]

ENDPOINTS = {
    "web-frontend": [("/", "GET"), ("/products", "GET"), ("/checkout", "GET")],
    "api-gateway": [("/api/v1/health", "GET"), ("/api/v1/search", "GET")],
    "auth-service": [("/api/v1/auth/login", "POST"), ("/api/v1/auth/register", "POST")],
    "catalog-service": [("/api/v1/products", "GET"), ("/api/v1/products/{product_id}", "GET")],
    "search-service": [("/api/v1/search", "GET")],
    "cart-service": [("/api/v1/cart/items", "POST"), ("/api/v1/cart", "GET")],
    "inventory-service": [("/api/v1/inventory/reserve", "POST"), ("/api/v1/inventory", "GET")],
    "order-service": [("/api/v1/orders", "POST"), ("/api/v1/orders/{order_id}", "GET")],
    "payment-service": [("/api/v1/payments", "POST"), ("/api/v1/payments/verify", "POST")],
    "notification-service": [("/api/v1/notifications", "POST")],
    "shipping-service": [("/api/v1/shipments", "POST"), ("/api/v1/shipments/{id}", "GET")],
    "refund-service": [("/api/v1/refunds", "POST")],
    "fraud-service": [("/api/v1/fraud/check", "POST")],
    "database": [("/internal/query", "POST")],
    "redis-cache": [("/internal/cache/get", "GET"), ("/internal/cache/set", "POST")],
    "message-broker": [("/internal/messages/publish", "POST")],
}

EVENT_META = {
    "navigation": ("web-frontend", "INFO"),
    "customer": ("auth-service", "INFO"),
    "cart": ("cart-service", "INFO"),
    "order": ("order-service", "INFO"),
    "payment": ("payment-service", "INFO"),
    "refund": ("refund-service", "INFO"),
    "fraud": ("fraud-service", "WARNING"),
    "application_error": ("api-gateway", "ERROR"),
    "performance": ("database", "WARNING"),
    "infrastructure": ("api-gateway", "ERROR"),
    "traffic": ("api-gateway", "WARNING"),
    "inventory": ("inventory-service", "INFO"),
    "shipping": ("shipping-service", "INFO"),
}

def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def weighted_choice(rng: random.Random, values):
    items, weights = zip(*values)
    return rng.choices(items, weights=weights, k=1)[0]

class Generator:
    def __init__(self, args):
        self.args = args
        self.rng = random.Random(args.seed)
        self.start = datetime.fromisoformat(args.start.replace("Z", "+00:00")).astimezone(timezone.utc)
        self.end = self.start + timedelta(days=args.days)
        self.events: list[dict[str, Any]] = []
        self.normal_count = 0
        self.scenario_count = 0
        self.sequence = 0
        self.scenario_summary = Counter()
        self.validation_errors: list[str] = []

    def timestamp(self) -> datetime:
        # Weighted time-of-day profile: quieter night, busier daytime/evening.
        day = self.rng.randrange(self.args.days)
        hour = weighted_choice(self.rng, [(h, 1 if h < 7 else 3 if h < 11 else 5 if h < 21 else 2) for h in range(24)])
        minute = self.rng.randrange(60)
        second = self.rng.randrange(60)
        micro = self.rng.randrange(1000) * 1000
        return self.start + timedelta(days=day, hours=hour, minutes=minute, seconds=second, microseconds=micro)

    def country_currency(self):
        country = weighted_choice(self.rng, [(x[0], x[2]) for x in COUNTRIES])
        currency = next(x[1] for x in COUNTRIES if x[0] == country)
        return country, currency

    def endpoint(self, service: str):
        path, method = self.rng.choice(ENDPOINTS.get(service, [("/internal/event", "POST")]))
        return path, method

    def add_event(self, event_type: str, action: str, *,
                  ts: datetime | None = None, service: str | None = None,
                  level: str | None = None, user_id=None, session_id=None,
                  order_id=None, payment_id=None, product=None, country=None,
                  currency=None, is_bot=False, is_suspicious=False,
                  status=None, http_status=None, response_ms=None, db_ms=None,
                  amount=None, payment_method=None, tags=None, extra=None,
                  trace_id=None, correlation_id=None, scenario=None,
                  message=None, method=None, endpoint=None, environment=None):
        self.sequence += 1
        default_service, default_level = EVENT_META.get(event_type, ("api-gateway", "INFO"))
        service = service or default_service
        level = level or default_level
        ts = ts or self.timestamp()
        country, default_currency = (country, currency) if country and currency else self.country_currency()
        currency = currency or default_currency
        endpoint, default_method = self.endpoint(service) if endpoint is None else (endpoint, "POST")
        method = method or default_method
        if http_status is None:
            http_status = self.rng.choices([200, 201, 202, 204, 400, 401, 403, 404, 409, 422, 429, 500, 502, 503, 504],
                                           [48, 9, 5, 3, 3, 2, 1, 5, 2, 2, 2, 7, 4, 4, 3])[0]
        if response_ms is None:
            response_ms = max(5, int(self.rng.lognormvariate(4.45, 0.65)))
        if db_ms is None and service in ("database", "order-service", "payment-service", "catalog-service"):
            db_ms = max(1, int(self.rng.lognormvariate(3.7, 0.7)))
        product_id, product_name, unit_price = product if product else (None, None, None)
        event_id = f"evt-{self.sequence:012d}"
        trace_id = trace_id or f"trc-{self.sequence:010d}"
        correlation_id = correlation_id or trace_id
        tags = list(tags or [])
        if is_bot:
            tags.append("bot_traffic")
        if is_suspicious:
            tags.append("fraud_suspected")
        if http_status >= 500:
            tags.append("http_5xx")
        elif http_status >= 400:
            tags.append("http_4xx")
        if response_ms >= 1000:
            tags.append("slow_response")

        record = {
            "@timestamp": iso(ts),
            "event_id": event_id,
            "event_type": event_type,
            "event_action": action,
            "level": level,
            "service": service,
            "environment": environment or self.rng.choice(["production", "staging", "development"]),
            "host": f"{service}-{self.rng.randint(1, 4):02d}",
            "message": message or action.replace("_", " ").capitalize(),
            "user_id": user_id,
            "session_id": session_id,
            "order_id": order_id,
            "payment_id": payment_id,
            "trace_id": trace_id,
            "correlation_id": correlation_id,
            "request_id": f"req-{self.sequence:012d}",
            "product_id": product_id,
            "product_name": product_name,
            "unit_price": round(unit_price, 2) if unit_price is not None else None,
            "http_method": method,
            "http_status": http_status,
            "endpoint": endpoint,
            "response_time_ms": response_ms,
            "db_latency_ms": db_ms,
            "country": country,
            "ip_address": f"{self.rng.randint(20, 223)}.{self.rng.randint(0,255)}.{self.rng.randint(0,255)}.{self.rng.randint(1,254)}",
            "user_agent": self.rng.choice(BOT_AGENTS if is_bot else USER_AGENTS),
            "is_bot": bool(is_bot),
            "is_suspicious": bool(is_suspicious),
            "currency": currency,
            "amount": round(float(amount), 2) if amount is not None else None,
            "payment_method": payment_method,
            "status": status,
            "tags": sorted(set(tags)),
            "extra_data": extra or {},
        }
        # Avoid null-heavy sparse fields in JSON while preserving stable schema.
        self.events.append(record)
        if scenario:
            self.scenario_summary[scenario] += 1
            self.scenario_count += 1
        else:
            self.normal_count += 1
        return record

    def generate_journey(self, remaining: int):
        user_num = self.rng.randint(10000, 99999)
        user_id = f"USR-{user_num}"
        session_id = f"SES-{self.sequence + 1:010d}"
        country, currency = self.country_currency()
        product = self.rng.choice(PRODUCTS)
        ts = self.timestamp()
        is_bot = self.rng.random() < self.args.bot_rate
        suspicious = self.rng.random() < self.args.fraud_rate
        journey_trace = f"trc-journey-{self.sequence + 1:08d}"
        steps = []

        # A session starts with one or more navigation events.
        steps.append(("navigation", "page_view", "web-frontend", "INFO", "page_view"))
        if self.rng.random() < 0.75:
            steps.append(("navigation", "product_view", "catalog-service", "INFO", "product_view"))
        if self.rng.random() < 0.30:
            steps.append(("navigation", "search", "search-service", "INFO", "search"))
        if self.rng.random() < 0.52:
            steps.append(("cart", "cart_item_added", "cart-service", "INFO", "add_to_cart"))
            if self.rng.random() < 0.18:
                steps.append(("cart", "cart_item_removed", "cart-service", "INFO", "remove_from_cart"))
            if self.rng.random() < 0.22:
                steps.append(("cart", "cart_abandoned", "cart-service", "WARNING", "cart_abandoned"))
            else:
                steps.append(("navigation", "checkout_started", "web-frontend", "INFO", "checkout_started"))
                if self.rng.random() < 0.78:
                    order_id = f"ORD-{self.sequence + 1:010d}"
                    payment_id = f"PAY-{self.sequence + 1:010d}"
                    quantity = self.rng.randint(1, 3)
                    subtotal = product[2] * quantity
                    discount = round(subtotal * self.rng.choice([0, 0, 0.05, 0.10]), 2)
                    shipping = self.rng.choice([0.0, 5.0, 7.5, 10.0])
                    tax = round((subtotal - discount) * self.rng.choice([0.0, 0.07, 0.19]), 2)
                    total = round(subtotal - discount + shipping + tax, 2)
                    payment_ok = self.rng.random() >= self.args.payment_failure_rate
                    steps.append(("order", "order_created", "order-service", "INFO", "created"))
                    if payment_ok:
                        steps.append(("payment", "payment_succeeded", "payment-service", "INFO", "success"))
                        steps.append(("order", "order_confirmed", "order-service", "INFO", "order_completed"))
                        if self.rng.random() < 0.035:
                            steps.append(("refund", "refund_completed", "refund-service", "INFO", "refunded"))
                    else:
                        steps.append(("payment", "payment_failed", "payment-service", "ERROR", "failed"))
                        if self.rng.random() < 0.35:
                            steps.append(("payment", "payment_retried", "payment-service", "WARNING", "retry"))
                else:
                    order_id = payment_id = None
        else:
            order_id = payment_id = None

        # Add occasional independent customer, technical, and inventory events.
        if self.rng.random() < 0.07:
            steps.append(("customer", self.rng.choice(["user_registered", "user_login", "login_failed"]),
                          "auth-service", "INFO", "success"))
        if self.rng.random() < self.args.error_rate:
            steps.append(("application_error", "dependency_error", "api-gateway", "ERROR", "error"))
        if self.rng.random() < self.args.slow_request_rate:
            steps.append(("performance", "slow_database_query", "database", "WARNING", "slow"))
        if self.rng.random() < 0.04:
            steps.append(("inventory", self.rng.choice(["stock_reserved", "stock_low", "stock_out"]),
                          "inventory-service", "WARNING", "updated"))

        # Only emit as many normal events as the remaining exact target allows.
        for idx, (etype, action, service, level, status) in enumerate(steps[:remaining]):
            ts_i = ts + timedelta(seconds=idx * self.rng.randint(2, 45))
            amount = None
            extra = {}
            if etype in ("order", "payment", "refund"):
                amount = round(product[2] * self.rng.randint(1, 3), 2)
                extra = {"transaction_type": action}
            if etype == "payment":
                extra["provider"] = self.rng.choice(["Stripe", "PayPal", "Adyen", "LocalBank"])
                extra["retry_attempt"] = 1 if action == "payment_retried" else 0
            if etype == "order":
                extra["quantity"] = self.rng.randint(1, 3)
            if etype == "refund":
                extra["refund_reason"] = self.rng.choice(["customer_request", "damaged_item", "late_delivery"])
            status_code = 200 if level == "INFO" else (502 if action == "dependency_error" else 500)
            self.add_event(
                etype, action, ts=ts_i, service=service, level=level,
                user_id=user_id, session_id=session_id,
                order_id=locals().get("order_id"), payment_id=locals().get("payment_id"),
                product=product, country=country, currency=currency,
                is_bot=is_bot, is_suspicious=suspicious and etype in ("fraud", "payment"),
                status=status, http_status=status_code,
                response_ms=(self.rng.randint(1000, 4500) if action == "slow_database_query" else None),
                amount=amount, payment_method=(self.rng.choice(["card", "paypal", "bank_transfer"]) if etype == "payment" else None),
                trace_id=journey_trace, correlation_id=locals().get("order_id") or journey_trace,
                tags=["journey_event"], extra=extra,
            )

    def generate_normal(self):
        target = self.args.count
        while self.normal_count < target:
            remaining = target - self.normal_count
            before = self.normal_count
            self.generate_journey(remaining)
            if self.normal_count == before:
                # Defensive fallback; should not normally happen.
                self.add_event("navigation", "page_view", status="page_view")
        # Normal event records are exactly --count.

    def inject_scenario_event(self, scenario, action, service, level, *,
                              ts, http_status, response_ms, tags, extra=None,
                              event_type=None, is_bot=False, is_suspicious=False):
        etype = event_type or ("traffic" if scenario in ("traffic_spike", "bot_attack") else
                               "payment" if scenario == "payment_spike" else
                               "performance" if scenario == "database_slowdown" else
                               "infrastructure")
        self.add_event(
            etype, action, ts=ts, service=service, level=level,
            http_status=http_status, response_ms=response_ms,
            is_bot=is_bot, is_suspicious=is_suspicious, tags=tags,
            extra={"scenario": scenario, **(extra or {})},
            scenario=scenario,
        )

    def inject_scenarios(self):
        # Payment failure burst.
        if self.args.payment_spike_count:
            center = self.start + timedelta(days=max(0, self.args.days // 2), hours=12)
            for i in range(self.args.payment_spike_count):
                ts = center + timedelta(seconds=self.rng.randint(0, max(1, self.args.payment_spike_duration * 60)))
                self.inject_scenario_event(
                    "payment_spike", "payment_failed", "payment-service", "ERROR",
                    ts=ts, http_status=self.rng.choice([500, 502, 503, 504]),
                    response_ms=self.rng.randint(800, 5000),
                    tags=["payment_failure", "injected_spike_test"],
                    extra={"failure_reason": self.rng.choice(["gateway_timeout", "issuer_declined", "provider_unavailable"]),
                           "spike_duration_minutes": self.args.payment_spike_duration},
                )
        # Traffic spikes, with configured bot share.
        for spike in range(self.args.traffic_spikes):
            center = self.start + timedelta(days=self.rng.randrange(self.args.days), hours=self.rng.choice([10, 15, 20]))
            for i in range(self.args.traffic_spike_events):
                bot = self.rng.random() < self.args.spike_bot_rate
                self.inject_scenario_event(
                    "traffic_spike", "traffic_spike_request", "api-gateway", "WARNING",
                    ts=center + timedelta(seconds=self.rng.randrange(120)),
                    http_status=self.rng.choices([200, 404, 429, 503], [35, 15, 35, 15])[0],
                    response_ms=self.rng.randint(20, 2500),
                    tags=["traffic_spike", "bot_traffic" if bot else "human_traffic"],
                    extra={"spike_number": spike + 1}, is_bot=bot,
                )
        # Database slowdown scenario: paired DB and dependent API events.
        for outage in range(self.args.database_slowdowns):
            center = self.start + timedelta(days=self.rng.randrange(self.args.days), hours=self.rng.choice([9, 14, 18]))
            for i in range(self.args.database_slowdown_events):
                ts = center + timedelta(seconds=i * self.rng.randint(5, 20))
                self.inject_scenario_event(
                    "database_slowdown", "slow_database_query", "database", "WARNING",
                    ts=ts, http_status=200, response_ms=self.rng.randint(1500, 8000),
                    tags=["slow_database", "database_degradation"],
                    extra={"db_latency_ms": self.rng.randint(1200, 7000), "scenario_number": outage + 1},
                    event_type="performance",
                )
                self.inject_scenario_event(
                    "database_slowdown", "dependent_request_slow", "order-service", "WARNING",
                    ts=ts + timedelta(milliseconds=self.rng.randint(10, 500)),
                    http_status=self.rng.choice([200, 502, 504]), response_ms=self.rng.randint(1800, 9000),
                    tags=["slow_response", "dependency_degradation"],
                    extra={"scenario_number": outage + 1}, event_type="performance",
                )
        # Service outages.
        for outage in range(self.args.service_outages):
            center = self.start + timedelta(days=self.rng.randrange(self.args.days), hours=self.rng.choice([8, 13, 19]))
            service = self.rng.choice(["payment-service", "order-service", "catalog-service", "auth-service"])
            for i in range(self.args.outage_events):
                self.inject_scenario_event(
                    "service_outage", "service_unavailable", service, "ERROR",
                    ts=center + timedelta(seconds=i * self.rng.randint(10, 30)),
                    http_status=self.rng.choice([502, 503, 504]), response_ms=self.rng.randint(2000, 10000),
                    tags=["service_outage", "availability_issue"],
                    extra={"affected_service": service, "scenario_number": outage + 1},
                    event_type="infrastructure",
                )
        # Fraud waves.
        if self.args.fraud_wave_events:
            center = self.start + timedelta(days=self.rng.randrange(self.args.days), hours=16)
            for i in range(self.args.fraud_wave_events):
                self.inject_scenario_event(
                    "fraud_wave", "suspicious_payment_activity", "fraud-service", "WARNING",
                    ts=center + timedelta(seconds=self.rng.randrange(600)),
                    http_status=self.rng.choice([200, 401, 403, 429]),
                    response_ms=self.rng.randint(30, 900),
                    tags=["fraud_suspected", "fraud_wave"],
                    extra={"risk_score": round(self.rng.uniform(0.75, 0.99), 3),
                           "reason": self.rng.choice(["velocity", "unusual_location", "multiple_payment_attempts"])},
                    event_type="fraud", is_suspicious=True,
                )

    def validate(self):
        ids = [e["event_id"] for e in self.events]
        if len(ids) != len(set(ids)):
            self.validation_errors.append("Duplicate event_id values found.")
        required = ["@timestamp", "event_id", "event_type", "event_action", "level", "service", "environment"]
        for i, e in enumerate(self.events):
            for field in required:
                if field not in e or e[field] is None:
                    self.validation_errors.append(f"Event {i} missing required field {field}.")
                    break
            try:
                datetime.fromisoformat(e["@timestamp"].replace("Z", "+00:00"))
            except Exception:
                self.validation_errors.append(f"Invalid timestamp in event {e.get('event_id')}.")
            if e["http_status"] is not None and not (100 <= int(e["http_status"]) <= 599):
                self.validation_errors.append(f"Invalid HTTP status in event {e['event_id']}.")
        return not self.validation_errors

    def report(self):
        by_type = Counter(e["event_type"] for e in self.events)
        by_level = Counter(e["level"] for e in self.events)
        by_service = Counter(e["service"] for e in self.events)
        bot_events = sum(1 for e in self.events if e["is_bot"])
        suspicious_events = sum(1 for e in self.events if e["is_suspicious"])
        timestamps = [e["@timestamp"] for e in self.events]
        return {
            "generator": "LogCommerce Synthetic Log Generator",
            "version": "2.0",
            "seed": self.args.seed,
            "configuration": vars(self.args),
            "counts": {
                "normal_events": self.normal_count,
                "scenario_events": self.scenario_count,
                "total_events": len(self.events),
                "bot_events": bot_events,
                "suspicious_events": suspicious_events,
            },
            "actual_rates": {
                "bot_rate_all_events": round(bot_events / max(1, len(self.events)), 5),
                "suspicious_rate_all_events": round(suspicious_events / max(1, len(self.events)), 5),
            },
            "distributions": {
                "event_type": dict(by_type),
                "level": dict(by_level),
                "service": dict(by_service),
                "scenario": dict(self.scenario_summary),
            },
            "time_range": {
                "first_event": min(timestamps) if timestamps else None,
                "last_event": max(timestamps) if timestamps else None,
            },
            "validation": {
                "passed": not self.validation_errors,
                "error_count": len(self.validation_errors),
                "errors": self.validation_errors[:100],
            },
        }

    def export(self):
        out = Path(self.args.output_dir)
        out.mkdir(parents=True, exist_ok=True)
        jsonl_path = out / "logs_ecommerce.jsonl"
        with jsonl_path.open("w", encoding="utf-8") as f:
            for event in self.events:
                f.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")

        if self.args.output_format in ("json", "all"):
            with (out / "logs_ecommerce.json").open("w", encoding="utf-8") as f:
                json.dump(self.events, f, ensure_ascii=False, indent=2)

        if self.args.output_format in ("csv", "all"):
            csv_path = out / "logs_ecommerce.csv"
            keys = sorted({k for e in self.events for k in e.keys()})
            with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                for event in self.events:
                    row = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                           for k, v in event.items()}
                    writer.writerow(row)

        report = self.report()
        with (out / "generation_report.json").open("w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        with (out / "generation_report.txt").open("w", encoding="utf-8") as f:
            f.write("LOGCOMMERCE GENERATION REPORT\n")
            f.write("=" * 34 + "\n")
            f.write(f"Seed: {self.args.seed}\n")
            f.write(f"Normal events: {self.normal_count:,}\n")
            f.write(f"Scenario events: {self.scenario_count:,}\n")
            f.write(f"Total events: {len(self.events):,}\n")
            f.write(f"Bot events: {report['counts']['bot_events']:,}\n")
            f.write(f"Suspicious events: {report['counts']['suspicious_events']:,}\n")
            f.write(f"Validation passed: {report['validation']['passed']}\n\n")
            for section in ("event_type", "level", "service", "scenario"):
                f.write(f"{section.upper()}\n")
                for key, value in report["distributions"][section].items():
                    f.write(f"  {key}: {value:,}\n")
                f.write("\n")
            if self.validation_errors:
                f.write("VALIDATION ERRORS\n")
                f.write("\n".join(self.validation_errors[:100]))

        return jsonl_path, report


def parse_args():
    script_dir = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(
        description="Generate realistic, correlated LogCommerce e-commerce logs.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--count", type=int, default=100000, help="Exact number of normal events; scenario events are added on top.")
    parser.add_argument("--days", type=int, default=7, help="Number of simulated days.")
    parser.add_argument("--start", default="2026-12-01T00:00:00Z", help="Start timestamp (ISO-8601).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--bot-rate", type=float, default=0.12, help="Bot probability for normal customer sessions.")
    parser.add_argument("--spike-bot-rate", type=float, default=0.65, help="Bot probability during traffic spikes.")
    parser.add_argument("--fraud-rate", type=float, default=0.02, help="Suspicious-session probability.")
    parser.add_argument("--error-rate", type=float, default=0.03, help="Probability of adding an application error to a session.")
    parser.add_argument("--slow-request-rate", type=float, default=0.02, help="Probability of adding a slow operation to a session.")
    parser.add_argument("--payment-failure-rate", type=float, default=0.08, help="Probability that a normal payment attempt fails.")
    parser.add_argument("--payment-spike-count", type=int, default=100, help="Number of injected payment-failure events.")
    parser.add_argument("--payment-spike-duration", type=int, default=5, help="Payment spike duration in minutes.")
    parser.add_argument("--traffic-spikes", type=int, default=2, help="Number of traffic spike windows.")
    parser.add_argument("--traffic-spike-events", type=int, default=150, help="Injected events per traffic spike.")
    parser.add_argument("--database-slowdowns", type=int, default=1, help="Number of database slowdown windows.")
    parser.add_argument("--database-slowdown-events", type=int, default=50, help="DB/API event pairs per slowdown.")
    parser.add_argument("--service-outages", type=int, default=1, help="Number of simulated service outages.")
    parser.add_argument("--outage-events", type=int, default=40, help="Events per outage.")
    parser.add_argument("--fraud-wave-events", type=int, default=100, help="Number of injected fraud-wave events; set 0 to disable.")
    parser.add_argument("--output-format", choices=["jsonl", "json", "csv", "all"], default="jsonl",
                        help="jsonl always generated; other formats are optional.")
    parser.add_argument(
        "--output-dir",
        default=str(script_dir / "generated_logs"),
        help="Output directory (defaults to script/generated_logs).",
    )
    args = parser.parse_args()

    for name in ("bot_rate", "spike_bot_rate", "fraud_rate", "error_rate",
                 "slow_request_rate", "payment_failure_rate"):
        value = getattr(args, name)
        if not 0 <= value <= 1:
            parser.error(f"--{name.replace('_', '-')} must be between 0 and 1.")
    for name in ("count", "days", "payment_spike_count", "payment_spike_duration",
                 "traffic_spikes", "traffic_spike_events", "database_slowdowns",
                 "database_slowdown_events", "service_outages", "outage_events",
                 "fraud_wave_events"):
        if getattr(args, name) < 0:
            parser.error(f"--{name.replace('_', '-')} cannot be negative.")
    if args.days == 0:
        parser.error("--days must be at least 1.")
    try:
        datetime.fromisoformat(args.start.replace("Z", "+00:00"))
    except ValueError:
        parser.error("--start must be a valid ISO-8601 timestamp.")
    return args


def main():
    args = parse_args()
    generator = Generator(args)
    print("[1/4] Generating normal correlated events...")
    generator.generate_normal()
    print("[2/4] Injecting anomaly and failure scenarios...")
    generator.inject_scenarios()
    print("[3/4] Validating generated dataset...")
    valid = generator.validate()
    print("[4/4] Exporting files...")
    jsonl_path, report = generator.export()

    print("\n" + "=" * 58)
    print("LOGCOMMERCE GENERATION COMPLETED")
    print("=" * 58)
    print(f"Normal events       : {generator.normal_count:,}")
    print(f"Scenario events     : {generator.scenario_count:,}")
    print(f"TOTAL EVENTS        : {len(generator.events):,}")
    print(f"Bot events          : {report['counts']['bot_events']:,}")
    print(f"Suspicious events   : {report['counts']['suspicious_events']:,}")
    print(f"Unique event types  : {len(report['distributions']['event_type'])}")
    print(f"Validation          : {'PASSED' if valid else 'FAILED'}")
    print(f"Main output         : {jsonl_path.resolve()}")
    print(f"Report              : {(Path(args.output_dir) / 'generation_report.txt').resolve()}")
    if not valid:
        print("\nValidation errors:")
        for error in generator.validation_errors[:20]:
            print(" -", error)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

