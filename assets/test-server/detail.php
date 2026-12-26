<?php require 'common.php'; $p = people()[(int)($_GET['id'] ?? 0)] ?? null; if (!$p) { http_response_code(404); exit; } ?>
<!doctype html><meta charset="utf-8"><h1><?= e($p['name']) ?></h1><p class="reg"><?= e($p['reg']) ?></p><p class="about">Call +91 9876543210 or person@example.com. Based in <?= e($p['city']) ?>.</p>
