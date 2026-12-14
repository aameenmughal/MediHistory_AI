def medical_event_to_text(event) -> str:

    parts = [
        f"Event Type: {event.event_type}",
        f"Title: {event.title}",
        f"Date: {event.event_date or 'Unknown'}",
        f"Summary: {event.summary}",
        f"Clinical Significance: {event.clinical_significance or 'Not specified'}",
        f"Priority: {event.priority}",
        f"Abnormality Status: {event.abnormality_status}",
    ]

    # Convert event details into readable text
    details = event.details.model_dump(
        exclude_none=True,
        exclude_unset=True
    )

    for key, value in details.items():
        parts.append(f"{key}: {value}")

    return "\n".join(parts)

def medical_history_to_chunks(history):

    events = (
        history.critical_findings
        + history.other_findings
        + history.medical_events
    )

    chunks = []

    for event in events:

        chunks.append({
            "event_id": event.event_id,
            "content": medical_event_to_text(event),
            "sources": [
                source.model_dump(mode="json")
                for source in event.sources
            ]
        })

    return chunks


def flatten_dict(data: dict, prefix: str = "") -> list[str]:
    parts = []

    for key, value in data.items():

        if isinstance(value, dict):
            parts.extend(
                flatten_dict(value, f"{prefix}{key}.")
            )

        elif isinstance(value, list):
            for item in value:
                parts.extend(
                    flatten_dict(
                        item if isinstance(item, dict) else {"value": item},
                        f"{prefix}{key}."
                    )
                )

        elif value is not None:
            parts.append(f"{prefix}{key}: {value}")

    return parts


def medical_event_to_text(event) -> str:

    parts = [
        f"Event Type: {event.event_type}",
        f"Title: {event.title}",
        f"Date: {event.event_date or 'Unknown'}",
        f"Summary: {event.summary}",
        f"Clinical Significance: {event.clinical_significance or 'Not specified'}",
        f"Priority: {event.priority}",
        f"Abnormality: {event.abnormality_status}",
    ]

    details = event.details.model_dump(
        mode="json",
        exclude_none=True,
        exclude_unset=True
    )

    parts.extend(flatten_dict(details))

    return "\n".join(parts)


def medical_history_to_chunks(history):

    events = (
        history.critical_findings
        + history.other_findings
        + history.medical_events
    )

    chunks = []

    for event in events:
        chunks.append({
            "event_id": event.event_id,
            "content": medical_event_to_text(event),
            "sources": [
                source.model_dump(mode="json")
                for source in event.sources
            ]
        })

    return chunks
