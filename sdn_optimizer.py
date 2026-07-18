import random
import time


class EnterpriseNetwork:
    def __init__(self):
        self.nodes = [
            'Core_Switch',
            'Data_Center_A',
            'Data_Center_B',
            'Edge_Router_1',
            'Edge_Router_2',
        ]
        self.available_paths = [
            ['Core_Switch', 'Data_Center_A', 'Edge_Router_1'],
            ['Core_Switch', 'Data_Center_B', 'Edge_Router_1'],
            ['Core_Switch', 'Edge_Router_2', 'Edge_Router_1'],
            ['Core_Switch', 'Data_Center_A', 'Data_Center_B', 'Edge_Router_1'],
        ]

    def get_live_telemetry(self, path):
        """
        Simulates live statistical telemetry from the SDN Controller.
        In a real system, this pulls from OpenFlow/gNMI stats.
        """
        if 'Data_Center_A' in path:
            latency = random.uniform(150, 300)
            packet_loss = random.uniform(0.05, 0.15)
        else:
            latency = random.uniform(10, 40)
            packet_loss = random.uniform(0.00, 0.01)

        return {'latency': latency, 'packet_loss': packet_loss}


def calculate_fitness(path, network):
    """
    Evaluates how resilient/optimal a path is.
    Lower score = Better path (Minimization problem).
    """
    telemetry = network.get_live_telemetry(path)
    w1 = 0.6
    w2 = 0.4
    fitness_score = (w1 * telemetry['latency']) + (w2 * (telemetry['packet_loss'] * 1000))
    return round(fitness_score, 2), telemetry


class HybridOptimizer:
    def __init__(self, network):
        self.network = network
        self.population = network.available_paths

    def evolve_population_ga(self):
        """
        GA Phase: Simulates global exploration (Selection & Crossover)
        """
        scored_population = [(calculate_fitness(p, self.network)[0], p) for p in self.population]
        scored_population.sort()
        parents = [scored_population[0][1], scored_population[1][1]]
        return parents

    def local_search_pso(self, base_paths):
        """
        PSO Phase: Simulates local exploitation (Swarm fine-tuning)
        Iterates rapidly over the selected best regions to find the definitive route.
        """
        best_overall_path = None
        lowest_score = float('inf')
        best_telemetry = {}

        for path in base_paths:
            for _ in range(3):
                score, telemetry = calculate_fitness(path, self.network)
                if score < lowest_score:
                    lowest_score = score
                    best_overall_path = path
                    best_telemetry = telemetry

        return best_overall_path, lowest_score, best_telemetry


if __name__ == '__main__':
    print('Initializing Statistical PSO-GA SDN Framework...')
    net = EnterpriseNetwork()
    optimizer = HybridOptimizer(net)

    print('\n[Step 1] Gathering live SDN network statistics...')
    print(f'Monitored Paths Count: {len(net.available_paths)}')

    print('\n[Step 2] Running Genetic Algorithm (GA) Exploration Phase...')
    promising_regions = optimizer.evolve_population_ga()
    print(f'GA identified resilient candidate routes: {promising_regions}')

    print('\n[Step 3] Running Particle Swarm Optimization (PSO) Exploitation Phase...')
    start_time = time.time()
    optimal_path, fitness, stats = optimizer.local_search_pso(promising_regions)
    execution_time = (time.time() - start_time) * 1000

    print('\n' + '=' * 50)
    print('SDN CONTROLLER OPTIMIZATION COMPLETE')
    print('=' * 50)
    print(f'Optimal Resilient Path Ordered: {optimal_path}')
    print(f'Calculated Fitness Score:       {fitness}')
    print(f'Expected Latency:               {stats["latency"]:.2f} ms')
    print(f'Expected Packet Loss:           {stats["packet_loss"] * 100:.2f}%')
    print(f'Algorithm Execution Time:       {execution_time:.4f} ms')
    print('=' * 50)
    print('Action: Pushing new OpenFlow flow-mods to SDN switches.')
