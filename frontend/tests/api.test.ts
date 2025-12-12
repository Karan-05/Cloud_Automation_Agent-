import { __testables } from '@/services/api';

const { transformers } = __testables;

describe('API transformers', () => {
	it('normalizes session payloads', () => {
		const session = transformers.session({
			id: 'abc',
			is_active: true,
			gcp_logged_in: false,
			created_at: '2025-01-01T00:00:00Z',
			updated_at: '2025-01-01T00:00:01Z',
		});

		expect(session).toEqual({
			id: 'abc',
			isConnected: true,
			isLoggedIn: false,
			startedAt: '2025-01-01T00:00:00Z',
			lastActivityAt: '2025-01-01T00:00:01Z',
		});
	});

	it('builds derived task values', () => {
		const task = transformers.task({
			id: 'task-1',
			command: 'Do something',
			status: 'completed',
			created_at: '2025-02-01T00:00:00Z',
			started_at: '2025-02-01T00:00:05Z',
			completed_at: '2025-02-01T00:00:10Z',
			error_message: null,
			result_summary: 'All good',
		});

		expect(task.duration).toBe(5000);
		expect(task.result?.success).toBe(true);
		expect(task.result?.message).toBe('All good');
		expect(task.error).toBeUndefined();
		expect(task.steps).toBe(0);
		expect(task.screenshots).toEqual([]);
	});

	it('maps structured result payloads', () => {
		const task = transformers.task({
			id: 'task-2',
			command: 'List vms',
			status: 'completed',
			created_at: '2025-02-01T00:00:00Z',
			started_at: null,
			completed_at: null,
			error_message: null,
			result_summary: null,
			result_payload: {
				capability: 'list_vms',
				columns: [{ key: 'name', label: 'Instance' }],
				resources: [{ name: 'vm-1' }],
			},
		});

		expect(task.result?.payload?.capability).toBe('list_vms');
		expect(task.result?.message).toBe('Result ready');
	});
});
