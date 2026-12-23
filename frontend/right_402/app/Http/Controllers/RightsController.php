<?php

namespace App\Http\Controllers;

use App\Services\Rights402Client;
use Illuminate\Http\Request;

class RightsController extends Controller
{
    public function catalog(Rights402Client $client)
    {
        $assets = $client->assets();

        return view('catalog', compact('assets'));
    }

    public function runAgent(Request $request, Rights402Client $client)
    {
        $validated = $request->validate([
            'task' => ['required', 'string', 'max:500'],
            'max_budget' => ['required', 'numeric', 'min:0.01'],
        ]);

        $budgetXlm = number_format((float) $validated['max_budget'], 2, '.', '');
        $commercial = $request->boolean('commercial_only');
        $derivative = $request->boolean('derivative_use');

        $runResult = $client->runAgent(
            $validated['task'],
            $budgetXlm,
            $commercial,
            $derivative
        );

        session(['last_run_result' => $runResult]);

        return redirect()->route('result', ['runId' => 'latest']);
    }

    public function result(string $runId)
    {
        $result = session('last_run_result');

        if (!$result) {
            return redirect()->route('catalog');
        }

        return view('result', compact('result', 'runId'));
    }

    public function receipt(string $receiptId, Rights402Client $client)
    {
        $receipt = $client->receipt($receiptId);

        return view('receipt', compact('receipt', 'receiptId'));
    }
}