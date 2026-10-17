class TransferProgress:
    """Aggregate sequential video/audio transfers; unknown sizes remain unknown."""
    def __init__(self, parts):
        self.parts = {str(p['id']): {'total': p.get('size') or 0, 'downloaded': 0, 'finished': False}
                      for p in parts}

    def update(self, format_id, downloaded, total, status, speed, eta):
        key = str(format_id)
        if key not in self.parts:
            if len(self.parts) == 1:
                key = next(iter(self.parts))
            else:
                self.parts[key] = {'total': 0, 'downloaded': 0, 'finished': False}
        part = self.parts[key]
        part['downloaded'] = downloaded
        if total: part['total'] = total
        if status == 'finished': part['finished'] = True
        values = list(self.parts.values())
        known = all(p['total'] for p in values)
        aggregate_bytes = sum(p['downloaded'] for p in values)
        aggregate_total = sum(p['total'] for p in values) if known else 0
        if known:
            fraction = aggregate_bytes / aggregate_total
            remaining = max(0, aggregate_total - aggregate_bytes) / speed if speed else None
        else:
            fraction = sum(1 if p['finished'] else min(1, p['downloaded'] / p['total']) if p['total'] else 0 for p in values) / len(values)
            remaining = eta if len(values) == 1 else None
        measurable = any(p['total'] or p['finished'] for p in values)
        return {'overall_downloaded': aggregate_bytes, 'overall_total': aggregate_total,
                'percent': min(99.9, 100 * fraction) if measurable else None, 'percent_estimated': not known,
                'overall_eta': remaining}
