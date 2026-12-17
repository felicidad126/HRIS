<?php

use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

it('memakai koneksi PostgreSQL, bukan SQLite', function () {
    expect(config('database.default'))->toBe('pgsql')
        ->and(DB::connection()->getDriverName())->toBe('pgsql');
});

it('memakai database khusus tes, bukan database pengembangan', function () {
    expect(app()->environment())->toBe('testing')
        ->and(DB::connection()->getDatabaseName())->toBe('hris_test');
});

it('mengunci zona waktu sesi database ke UTC', function () {
    expect(DB::scalar('show time zone'))->toBe('UTC');
});

it('menyimpan kolom waktu sebagai timestamptz', function (string $tabel, string $kolom) {
    expect(Schema::getColumnType($tabel, $kolom))->toBe('timestamptz');
})->with([
    ['users', 'created_at'],
    ['users', 'updated_at'],
    ['users', 'email_verified_at'],
    ['password_reset_tokens', 'created_at'],
    ['failed_jobs', 'failed_at'],
]);

it('menyimpan waktu sebagai UTC dan membacanya kembali tanpa bergeser', function () {
    // 08.30 UTC sama dengan 15.30 WIB.
    $this->travelTo('2027-01-15 08:30:00');

    $pengguna = User::factory()->create();

    $jamWib = DB::scalar(
        "select to_char(created_at at time zone 'Asia/Jakarta', 'YYYY-MM-DD HH24:MI') from users where id = ?",
        [$pengguna->id],
    );

    expect($pengguna->fresh()->created_at->toIso8601String())->toBe('2027-01-15T08:30:00+00:00')
        ->and($jamWib)->toBe('2027-01-15 15:30');
});
