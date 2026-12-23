<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class RightsController extends Controller
{
    public function catalog()
    {
        return view('catalog');
    }

    public function runAgent(Request $request)
    {
        // Later: pass $request to RightsApiService -> Python FastAPI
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