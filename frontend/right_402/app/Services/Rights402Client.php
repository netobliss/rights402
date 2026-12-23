<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Throwable;

class Rights402Client
{
    private string $base;

    public function __construct()
    {
        $this->base = rtrim(env('RIGHTS402_API_URL', 'http://127.0.0.1:8000'), '/');
    }

    public function assets(): array
    {
        try {
            return Http::timeout(4)
                ->get($this->base . '/api/v1/assets')
                ->throw()
                ->json('assets', []);
        } catch (Throwable $e) {
            return $this->fallbackAssets();
        }
    }

    public function runAgent(string $task, string $budgetXlm, bool $commercial, bool $derivative): array
    {
        try {
            return Http::timeout(15)
                ->post($this->base . '/api/v1/agent/run', [
                    'task' => $task,
                    'budget_xlm' => $budgetXlm,
                    'commercial_use' => $commercial,
                    'derivative_use' => $derivative,
                ])
                ->throw()
                ->json();
        } catch (Throwable $e) {
            return $this->fallbackRunAgent($budgetXlm, $commercial, $derivative);
        }
    }

    public function receipt(string $id): array
    {
        try {
            return Http::timeout(4)
                ->get($this->base . '/api/v1/receipts/' . $id)
                ->throw()
                ->json();
        } catch (Throwable $e) {
            return $this->fallbackReceipt($id);
        }
    }

    public function previewUrl(array $asset): string
    {
        if (empty($asset['preview_url'])) {
            return '';
        }

        // Support full URLs or backend-relative paths
        if (str_starts_with($asset['preview_url'], 'http')) {
            return $asset['preview_url'];
        }

        return $this->base . $asset['preview_url'];
    }

    private function fallbackAssets(): array
    {
        return [
            [
                'id' => 'asset_001',
                'title' => 'Lagos skyline at dusk',
                'creator_name' => 'Ada Creator',
                'category' => 'photo',
                'price_xlm' => '0.50',
                'commercial_use_allowed' => true,
                'derivative_use_allowed' => false,
                'attribution_required' => true,
                'licence_days' => 30,
                'preview_url' => '',
                'file_hash' => 'sha256:9f86d081884c7d659a2feaa0c55ad015',
            ],
            [
                'id' => 'asset_011',
                'title' => 'Afrobeats Guitar Loop (Lulu)',
                'creator_name' => 'Lulu Sounds',
                'category' => 'audio',
                'price_xlm' => '0.80',
                'commercial_use_allowed' => true,
                'derivative_use_allowed' => true,
                'attribution_required' => true,
                'licence_days' => 30,
                'preview_url' => '',
                'file_hash' => 'sha256:4b227777d4dd1fc61c6f884f48641d02',
            ],
            [
                'id' => 'asset_012',
                'title' => 'Lagos Street Shopfront',
                'creator_name' => 'Tunde Visuals',
                'category' => 'photo',
                'price_xlm' => '0.70',
                'commercial_use_allowed' => true,
                'derivative_use_allowed' => false,
                'attribution_required' => true,
                'licence_days' => 30,
                'preview_url' => '',
                'file_hash' => 'sha256:e7f6c011776e8db7cd330b54174fd76f',
            ],
        ];
    }

    private function fallbackRunAgent(string $budgetXlm, bool $commercial, bool $derivative): array
    {
        $budget = (float) $budgetXlm;
        $decisions = [];
        $chosen = null;

        foreach ($this->fallbackAssets() as $asset) {
            $price = (float) $asset['price_xlm'];

            if ($commercial && !$asset['commercial_use_allowed']) {
                $decisions[] = ['asset_id' => $asset['id'], 'action' => 'rejected', 'reason' => 'Commercial use not allowed'];
                continue;
            }

            if ($derivative && !$asset['derivative_use_allowed']) {
                $decisions[] = ['asset_id' => $asset['id'], 'action' => 'rejected', 'reason' => 'Sampling / derivative use not allowed'];
                continue;
            }

            if ($price > $budget) {
                $decisions[] = ['asset_id' => $asset['id'], 'action' => 'rejected', 'reason' => 'Over budget'];
                continue;
            }

            if ($chosen === null) {
                $chosen = $asset;
                $decisions[] = ['asset_id' => $asset['id'], 'action' => 'chosen', 'reason' => 'Within budget and matches all licence rules (demo fallback)'];
            } else {
                $decisions[] = ['asset_id' => $asset['id'], 'action' => 'rejected', 'reason' => 'Another valid asset was selected first'];
            }
        }

        if ($chosen === null) {
            return [
                'status' => 'refused',
                'reason' => 'No asset fits the budget and licence rules (demo fallback)',
                'decisions' => $decisions,
            ];
        }

        $spent = (float) $chosen['price_xlm'];
        $remaining = $budget - $spent;

        return [
            'status' => 'licensed',
            'chosen_asset_id' => $chosen['id'],
            'amount_spent_xlm' => number_format($spent, 2, '.', ''),
            'budget_remaining_xlm' => number_format($remaining, 2, '.', ''),
            'decisions' => $decisions,
            'receipt' => $this->fallbackReceipt('receipt_demo_' . $chosen['id']),
            'draft_text' => "Demo draft using {$chosen['title']} by {$chosen['creator_name']}, licensed via Rights402.",
        ];
    }

    private function fallbackReceipt(string $id): array
    {
        return [
            'id' => $id,
            'asset_id' => 'asset_001',
            'creator_name' => 'Ada Creator',
            'price_xlm' => '0.50',
            'permitted_use' => 'commercial',
            'issued_at' => '2026-12-23T12:00:00Z',
            'expires_at' => '2027-01-22T12:00:00Z',
            'file_hash' => 'sha256:9f86d081884c7d659a2feaa0c55ad015',
            'stellar_tx_hash' => 'demo_offline_no_testnet_tx_submitted',
            'attribution_text' => 'Photo by Ada Creator, licensed via Rights402',
        ];
    }
}