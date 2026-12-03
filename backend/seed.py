from datetime import datetime, timedelta, timezone
import argparse

from backend.database import SessionLocal
from backend import models


def seed() -> None:
    db = SessionLocal()
    try:
        existing_sample = db.query(models.Application).filter(models.Application.metadata_["sample"].as_boolean()).first()
        if existing_sample:
            print("Seed skipped: sample data already exists.")
            return
        now = datetime.now(timezone.utc)
        apps = [
            models.Application(name="Customer Support RAG", description="Support answer pipeline", framework="LangChain", environment="Production", status="active", metadata_={"sample": True}),
            models.Application(name="Document Intelligence", description="Document extraction pipeline", framework="LlamaIndex", environment="Production", status="active", metadata_={"sample": True}),
            models.Application(name="Legal Document QA", description="Legal QA workflow", framework="LangGraph", environment="Development", status="active", metadata_={"sample": True}),
        ]
        db.add_all(apps)
        db.flush()

        for index, app in enumerate(apps):
            for trace_index in range(4):
                start = now - timedelta(hours=index, minutes=trace_index * 12)
                duration = 600 + index * 250 + trace_index * 90
                trace = models.Trace(
                    application_id=app.id,
                    trace_id=f"sample-tr-{index}-{trace_index}",
                    name=f"Sample request {trace_index + 1}",
                    status="error" if trace_index == 1 and index == 1 else "success",
                    start_time=start,
                    end_time=start + timedelta(milliseconds=duration),
                    duration=duration,
                    model_name="gpt-4o-mini" if index == 0 else "claude-3-5-sonnet",
                    prompt_tokens=800 + trace_index * 100,
                    completion_tokens=250 + trace_index * 40,
                    total_tokens=1050 + trace_index * 140,
                    estimated_cost=0.0015 + trace_index * 0.0002,
                    metadata_={"sample": True},
                )
                db.add(trace)
                db.flush()
                db.add_all([
                    models.Span(trace_id=trace.id, name="Retrieval", span_type="retrieval", status="success", start_time=start, end_time=start + timedelta(milliseconds=duration // 3), duration=duration // 3, metadata_={"sample": True}),
                    models.Span(trace_id=trace.id, name="Generation", span_type="llm", status=trace.status, start_time=start + timedelta(milliseconds=duration // 3), end_time=start + timedelta(milliseconds=duration), duration=duration * 2 // 3, metadata_={"sample": True}),
                ])
                db.add(models.Log(application_id=app.id, trace_id=trace.id, log_level="ERROR" if trace.status == "error" else "INFO", message="Sample trace completed with an error" if trace.status == "error" else "Sample trace completed", source="seed", metadata_={"sample": True}, timestamp=start))
        db.add(models.Metric(application_id=apps[0].id, metric_name="requests", metric_value=12, unit="count", timestamp=now, labels={"sample": "true"}))
        db.add(models.TestRun(application_id=apps[0].id, name="Sample RAG correctness suite", status="passed", total_tests=50, passed_tests=47, failed_tests=3, start_time=now - timedelta(minutes=15), completion_time=now, summary={"sample": True}))
        db.flush()
        incident = models.Incident(application_id=apps[1].id, title="Sample elevated latency", description="Development seed incident.", severity="high", status="investigating", incident_type="latency")
        db.add(incident)
        db.flush()
        db.add(models.Diagnosis(incident_id=incident.id, diagnosis_type="manual_placeholder", summary="This is sample data, not an AI-generated diagnosis.", recommendations=["Review trace spans"], evidence=[{"sample": True}]))
        db.commit()
        print("Seed data created. All records are marked with metadata.sample=true.")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.parse_args()
    seed()
