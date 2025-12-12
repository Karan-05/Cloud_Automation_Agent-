import React from 'react';
import { render, screen } from '@testing-library/react';
import { CapabilityResultCard } from '@/components/results/CapabilityResultCard';

describe('CapabilityResultCard', () => {
	it('renders tabular resources and metrics', () => {
		render(
			<CapabilityResultCard
				headline="Structured result"
				payload={{
					capability: 'list_vms',
					parameters: { project_id: 'demo-project', zone: 'us-central1-a' },
					columns: [
						{ key: 'name', label: 'Instance' },
						{ key: 'status', label: 'Status' },
					],
					resources: [
						{ name: 'vm-01', status: 'RUNNING' },
						{ name: 'vm-02', status: 'TERMINATED' },
					],
					metrics: { running: 1, total: 2 },
				}}
			/>
		);

		expect(screen.getByText('Structured result')).toBeInTheDocument();
		expect(screen.getByText('vm-01')).toBeInTheDocument();
		expect(screen.getByText('vm-02')).toBeInTheDocument();
		expect(screen.getByText('Project: demo-project')).toBeInTheDocument();
		expect(screen.getByText(/running: 1/i)).toBeInTheDocument();
	});
});
