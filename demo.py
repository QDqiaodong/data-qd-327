from pathlib import Path
from tempfile import TemporaryDirectory

from retention import Archive, DeletionBlocked


def exercise(path):
    archive = Archive(path)
    archive.store('logs-1', b'archived', until=10)
    results = []
    for now, active in [(9, ()), (10, ('review', 'audit')), (11, ('audit',))]:
        for hold in active:
            archive.hold('logs-1', hold)
        try:
            archive.delete('logs-1', now)
        except DeletionBlocked as error:
            results.append(str(error))
        else:
            raise AssertionError('protected data was deleted')
        assert archive.read('logs-1') == b'archived'
        archive.release('logs-1', 'review')
        archive = Archive(path)
    assert archive.release('logs-1', 'audit')
    archive.delete('logs-1', 11)
    try:
        Archive(path).read('logs-1')
    except KeyError:
        return results
    raise AssertionError('deleted bytes were visible')


EXPECTED = ['retention period is active', 'one or more holds are active', 'one or more holds are active']
if __name__ == '__main__':
    with TemporaryDirectory() as temp:
        assert exercise(Path(temp) / 'archive.db') == EXPECTED
        print('retention=blocked holds=blocked one_hold_remaining=blocked last_release=deleted')
