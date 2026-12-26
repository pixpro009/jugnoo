<?php require 'common.php'; // Page number in the URL; repeats the last page for ever, as many PHP sites do.
$page = max(1, min(8, (int)($_GET['page'] ?? 1))); ?><!doctype html><meta charset="utf-8"><table id="results"><tbody>
<?php foreach (array_slice(people(), ($page-1)*8, 8) as $p) echo '<tr><td>'.e($p['name']).'</td><td>'.e($p['role']).'</td><td>'.e($p['city']).'</td></tr>'; ?></tbody></table>
