<?php
session_start();
// Invented records only. No real person appears here.
function people(): array {
  $roles = ['Registered Architect', 'Civil Engineer', 'Registered Architect, Revit and BIM coordination',
            'Civil Engineer, construction project management', 'Software Architect', 'Accountant'];
  $out = [];
  for ($i = 1; $i <= 60; $i++) $out[$i] = ['id'=>$i, 'name'=>sprintf('Test Person %03d', $i),
    'role'=>$roles[$i % 6], 'city'=>$i % 2 ? 'Delhi' : 'Pune', 'reg'=>sprintf('TEST/%04d', $i)];
  return $out;
}
function e($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
