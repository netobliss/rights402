<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>@yield('title', 'Rights402') — Autonomous Asset Licensing</title>

    <!-- Google Font: Inter -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">

    <!-- Bootstrap 5.3 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">

    <!-- Custom Grey + Glassmorphism Overrides -->
    <link rel="stylesheet" href="{{ asset('css/custom.css') }}">
</head>
<body>

    <!-- Sticky Glassmorphic Navbar -->
    <nav class="navbar navbar-expand-lg sticky-top glass-navbar py-3">
        <div class="container">
            <a class="navbar-brand fw-bold d-flex align-items-center gap-2 text-dark" href="{{ route('catalog') }}">
                <span class="d-inline-block rounded-3 bg-primary text-white px-2 py-1 fs-6">R4</span>
                <span>Rights402</span>
            </a>

            <div class="d-flex align-items-center gap-2">
                <span class="badge rounded-pill bg-success-subtle text-success border border-success-subtle px-3 py-2 fw-medium">
                    ● Stellar Testnet
                </span>
                <span class="r402-hash d-none d-md-inline">
                    Agent: GDEMO...7X4Q
                </span>
            </div>
        </div>
    </nav>

    <!-- Main Page Content -->
    <main class="container py-5">
        @yield('content')
    </main>

    <!-- Task & Budget Modal Partial -->
    @include('partials.task-modal')

    <!-- Bootstrap 5.3 JS Bundle -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    @stack('scripts')
</body>
</html>