<?php require 'common.php';
if (empty($_SESSION['token'])) $_SESSION['token'] = bin2hex(random_bytes(8));
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
  if (($_POST['token'] ?? '') !== $_SESSION['token']) { http_response_code(400); exit('Bad token'); }
  $_SESSION['city'] = $_POST['city'] ?? '';
}
?><!doctype html><meta charset="utf-8"><title>Test directory</title>
<form method="post" action="search.php"><input type="hidden" name="token" value="<?= e($_SESSION['token']) ?>">
<select name="city"><option>Delhi</option><option>Pune</option></select><button>Search</button></form>
<?php if (!empty($_SESSION['city'])):
  $all = array_values(array_filter(people(), fn($p) => $p['city'] === $_SESSION['city']));
  $pages = (int)ceil(count($all) / 8); $page = max(1, min($pages, (int)($_GET['page'] ?? 1))); ?>
<table id="results"><thead><tr><th>Name<th>Role<th>City<th>Contact</tr></thead><tbody>
<?php foreach (array_slice($all, ($page-1)*8, 8) as $p): ?>
<tr><td><a href="detail.php?id=<?= $p['id'] ?>"><?= e($p['name']) ?></a></td><td><?= e($p['role']) ?></td><td><?= e($p['city']) ?></td><td>person<?= $p['id'] ?>@example.com 98765 43210</td></tr>
<?php endforeach ?></tbody></table>
<?php if ($page < $pages): ?><a class="next" href="search.php?page=<?= $page+1 ?>">Next</a><?php endif; endif ?>
