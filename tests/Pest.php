<?php

use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/*
|--------------------------------------------------------------------------
| Tes Feature
|--------------------------------------------------------------------------
|
| Tes Feature menyalakan aplikasi Laravel dan memakai database PostgreSQL
| `hris_test` (diatur di phpunit.xml). Migrasi dijalankan sekali, lalu tiap
| tes dibungkus transaksi yang dibatalkan di akhir. Tes Unit tidak
| menyalakan aplikasi.
|
*/

pest()->extend(TestCase::class)
    ->use(RefreshDatabase::class)
    ->in('Feature');
