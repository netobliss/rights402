<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class RightsController extends Controller
{
    public function catalog()
    {
        $assets = [
            [
                'id' => 'asset-001',
                'title' => 'Fintech Dashboard Hero Banner',
                'category' => 'Graphic Design',
                'price_xlm' => 2.50,
                'licence_type' => 'Commercial',
                'attribution_required' => false,
                'expires_at' => '2027-12-31',
                'creator_wallet' => 'GC7A...K92M',
                'description' => 'Clean vector hero graphic suited for commercial SaaS landing pages and pitch decks.',
            ],
            [
                'id' => 'asset-002',
                'title' => 'Minimalist Isometric Icon Pack',
                'category' => 'UI Assets',
                'price_xlm' => 4.00,
                'licence_type' => 'Commercial',
                'attribution_required' => true,
                'expires_at' => '2027-06-30',
                'creator_wallet' => 'GB4F...P18X',
                'description' => 'Set of 40 monochrome fintech icons in SVG format. Attribution line required in footer.',
            ],
            [
                'id' => 'asset-003',
                'title' => 'Editorial Dark Mode Abstract Loop',
                'category' => 'Motion Graphic',
                'price_xlm' => 1.75,
                'licence_type' => 'Non-Commercial',
                'attribution_required' => true,
                'expires_at' => '2027-03-15',
                'creator_wallet' => 'GD9L...V44Q',
                'description' => 'Subtle gradient background loop restricted to personal, research, or non-commercial demos.',
            ],
            [
                'id' => 'asset-004',
                'title' => 'Enterprise Brand Identity Kit',
                'category' => 'Brand Kit',
                'price_xlm' => 12.00,
                'licence_type' => 'Commercial',
                'attribution_required' => false,
                'expires_at' => '2028-01-01',
                'creator_wallet' => 'GA2T...M88R',
                'description' => 'Full typography, color tokens, and slide deck templates for commercial product launches.',
            ],
        ];

        return view('catalog', compact('assets'));
    }

    public function runAgent(Request $request)
    {
        return redirect()->route('result', ['runId' => 'demo-run-001']);
    }

    public function result(string $runId)
    {
        return view('result', ['runId' => $runId]);
    }

    public function receipt(string $receiptId)
    {
        return view('receipt', ['receiptId' => $receiptId]);
    }
}