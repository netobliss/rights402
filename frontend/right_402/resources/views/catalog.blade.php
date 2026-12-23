@extends('layouts.app')

@section('title', 'Catalog — Rights402')

@section('content')
    <!-- Header & Primary Action -->
    <div class="row align-items-end justify-content-between g-3 mb-5">
        <div class="col-lg-7">
            <span class="badge rounded-pill bg-white text-secondary border px-3 py-2 mb-3 fw-medium">
                Autonomous Asset Licensing • Stellar Testnet
            </span>
            <h1 class="display-6 fw-bold text-dark mb-2" style="letter-spacing: -0.02em;">
                Digital Asset Catalog
            </h1>
            <p class="text-secondary mb-0">
                Browse licensable assets with clear pricing and usage terms. Let the Rights402 agent filter, pay in XLM, verify file hashes, and issue your receipt.
            </p>
        </div>
        <div class="col-lg-auto">
            <button
                type="button"
                class="btn btn-primary btn-lg px-4 shadow-sm"
                data-bs-toggle="modal"
                data-bs-target="#runAgentModal"
            >
                + Run Agent Task
            </button>
        </div>
    </div>

    <!-- Subtle Glassmorphic Summary Bar -->
    <div class="glass-surface rounded-4 p-4 mb-5">
        <div class="row g-4">
            <div class="col-6 col-md-4">
                <div class="text-secondary small fw-medium mb-1">Catalog Assets</div>
                <div class="r402-figure fs-2 text-dark">{{ count($assets) }}</div>
            </div>
            <div class="col-6 col-md-4">
                <div class="text-secondary small fw-medium mb-1">Commercial Ready</div>
                <div class="r402-figure fs-2 text-dark">
                    {{ collect($assets)->where('licence_type', 'Commercial')->count() }}
                </div>
            </div>
            <div class="col-12 col-md-4">
                <div class="text-secondary small fw-medium mb-1">Demo Agent Budget Cap</div>
                <div class="r402-figure fs-2 text-primary">5.00 <span class="fs-6 fw-semibold text-secondary">XLM</span></div>
            </div>
        </div>
    </div>

    <!-- Asset Grid -->
    <div class="d-flex justify-content-between align-items-center mb-3">
        <h5 class="fw-semibold text-dark mb-0">Available Assets</h5>
        <span class="text-secondary small">Showing {{ count($assets) }} items</span>
    </div>

    <div class="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">
        @foreach($assets as $asset)
            @include('partials.asset-card', ['asset' => $asset])
        @endforeach
    </div>
@endsection